/** A character's or a scene's picture, as the library draws it. A figure from a picture shows its front. */
export const libraryPicture = (kind, name, item) =>
  item.figure ? `/api/figures/${name}/turn-0.webp` : `/api/library/${kind}/${name}/picture`;
