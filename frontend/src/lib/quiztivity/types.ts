// SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)
//
// SPDX-License-Identifier: MPL-2.0

export enum QuizTivityTypes {
	// eslint-disable-next-line no-unused-vars
	SLIDE = 'SLIDE',
	// eslint-disable-next-line no-unused-vars
	PDF = 'PDF',
	// eslint-disable-next-line no-unused-vars
	MEMORY = 'MEMORY',
	// eslint-disable-next-line no-unused-vars
	MARKDOWN = 'MARKDOWN',
	// eslint-disable-next-line no-unused-vars
	ABCD = 'ABCD'
}

export interface Pdf {
	url: string;
}

export interface MemoryCard {
	image?: string;
	text?: string;
	id: string;
}

export interface Memory {
	cards: MemoryCard[][];
}

export interface Markdown {
	markdown: string;
}

export interface AbcdAnswer {
	answer: string;
	correct: boolean;
}

export interface Abcd {
	question: string;
	answers: AbcdAnswer[];
}

export type QuizTivityPage = { title?: string; id?: string } & (
	| { type: QuizTivityTypes.MARKDOWN; data: Markdown }
	| { type: QuizTivityTypes.MEMORY; data: Memory }
	| { type: QuizTivityTypes.ABCD; data: Abcd }
	| { type: QuizTivityTypes.PDF | QuizTivityTypes.SLIDE; data: Pdf }
);

export const page_labels = {
	[QuizTivityTypes.MARKDOWN]: 'Text and instructions',
	[QuizTivityTypes.MEMORY]: 'Matching pairs',
	[QuizTivityTypes.ABCD]: 'Multiple choice',
	[QuizTivityTypes.PDF]: 'PDF',
	[QuizTivityTypes.SLIDE]: 'Slide'
};

export interface Data {
	id?: string;
	title: string;
	pages: QuizTivityPage[];
}
