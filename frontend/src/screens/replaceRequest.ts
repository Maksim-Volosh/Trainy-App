/** "Replace today" on the home screen: the workout opens on this exercise's choices. */
let wanted: number | null = null;

export const askToReplace = (exerciseId: number) => {
  wanted = exerciseId;
};

export function takeReplaceRequest(): number | null {
  const found = wanted;
  wanted = null;
  return found;
}
