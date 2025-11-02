export type StepLink = {
  to: string;
  title: any;
  disabled: boolean;
  unavailable?: boolean;
  active?: boolean;
  isStatic?: boolean;
};

export type PageFAQQuestion = {
  question: string;
  answer: string;
};

export enum CalendarMode {
  WEEK = 'week',
  MONTH = 'month'
}

export type ImageUrl = {
  image_url: string;
};
