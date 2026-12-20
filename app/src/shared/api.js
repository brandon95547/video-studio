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
    throw new Error('The studio isn’t answering. Start it again, then reload this page.');
  }
  const data = await answer.json().catch(() => ({}));
  if (!answer.ok) throw new Error(data.error ?? 'Something in that request wasn’t right.');
  return data;
}
