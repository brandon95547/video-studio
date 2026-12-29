/** What a refusal says, ready to show. again: the fault was not the person's, so the same try may work. */
function refusal(status, data) {
  const error = new Error(data.error ?? 'Something in that request wasn’t right.');
  error.again = status >= 500;
  return error;
}

function noAnswer() {
  const error = new Error('The studio isn’t answering. Start it again, then reload this page.');
  error.again = true;
  return error;
}

/** Every call to the server. A refusal becomes an Error whose message can be shown as it is. */
export async function api(path, { method = 'GET', json, body } = {}) {
  let answer;
  try {
    answer = await fetch(`/api${path}`, {
      method,
      body: json === undefined ? body : JSON.stringify(json),
      headers: json === undefined ? {} : { 'Content-Type': 'application/json' },
    });
  } catch {
    throw noAnswer();
  }
  const data = await answer.json().catch(() => ({}));
  if (!answer.ok) throw refusal(answer.status, data);
  return data;
}

/**
 * Sends a file, saying how much of it has gone: onPart(0 to 1). fetch can't say that, so this is the older way.
 * Aborting the signal stops the sending. Once the whole file has gone it is too late for that, and the answer
 * still comes, so the caller can undo what it started.
 */
export function send(path, file, { onPart, signal }) {
  return new Promise((resolve, reject) => {
    const request = new XMLHttpRequest();
    let gone = false;
    request.upload.onprogress = (e) => e.lengthComputable && onPart(e.loaded / e.total);
    request.upload.onload = () => {
      gone = true;
      onPart(1);
    };
    request.onload = () => {
      let data = {};
      try {
        data = JSON.parse(request.responseText);
      } catch {
        // Not the studio's own answer: the status says enough.
      }
      if (request.status < 400) resolve(data);
      else reject(refusal(request.status, data));
    };
    request.onerror = () => reject(noAnswer());
    request.onabort = () => reject(new DOMException('Canceled.', 'AbortError'));
    signal.addEventListener('abort', () => gone || request.abort());
    request.open('POST', `/api${path}`);
    request.send(file);
  });
}
