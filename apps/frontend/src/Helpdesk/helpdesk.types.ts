import { Nullable } from '@/typings/global';

export type HelpdeskArticleType = {
  title: string;
  description: Nullable<string>;
  text: string;
  slug_en: string;
  slug_nl: string;
};

export type HelpdeskCategoryType = {
  name: string;
  slug_en: string;
  slug_nl: string;
};
