/** A panel's scrolling body, and the line at its foot. */
export function Body({ children }) {
  return <div className="slideout-body">{children}</div>;
}

export function Foot({ children }) {
  return <div className="slideout-foot">{children}</div>;
}
