/** Lets any screen open an article: Home registers how, the screens only name the article. */
let opener: ((id: string) => void) | undefined;

export function setArticleOpener(open: ((id: string) => void) | undefined): void {
  opener = open;
}

export const openArticle = (id: string): void => opener?.(id);

let knowledge: (() => void) | undefined;

export function setKnowledgeOpener(open: (() => void) | undefined): void {
  knowledge = open;
}

/** The «Programs · Knowledge» tab on its knowledge side. */
export const openKnowledge = (): void => knowledge?.();
