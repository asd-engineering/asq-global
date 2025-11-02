import { Nullable } from '@/typings/global';

type HowToImageType = {
  alt: string;
  src: string;
};

export type HowToStoryType = {
  image: HowToImageType;
  title: string;
  date: string;
  link: string;
};

export type TranslatedSlugType = {
  lang: string;
  name: string;
  path: string;
};

export type ContentType = {
  author: string;
  block: BlockType[];
  component: string;
  description: string;
  is_featured: boolean;
  metadata: MetaDataType;
  thumbnail: ThumbnailType;
  created_at: string;
  default_full_slug: string;
  first_published_at: string;
  full_slug: string;
  group_id: string;
  id: number;
  is_startpage: boolean;
  lang: string;
  meta_data: any;
  name: string;
  parent_id: number;
  path: string;
  position: number;
  published_at: string;
  release_id: Nullable<number>;
  slug: string;
  sort_by_date: Nullable<string>;
  tag_list: string[];
  translated_slugs: TranslatedSlugType[];
  uuid: string;
};

export type HowToArticleType = {
  alternates: any[];
  content: ContentType;
  created_at: string;
  default_full_slug: string;
  first_published_at: string;
  full_slug: string;
  group_id: string;
  id: number;
  is_startpage: boolean;
  lang: string;
  meta_data: Nullable<string>;
  name: string;
  parent_id: number;
  path: string;
  position: number;
  published_at: string;
  release_id: Nullable<number>;
  slug: string;
  sort_by_date: Nullable<string>;
  tag_list: string[];
  translated_slugs: TranslatedSlugType[];
  uuid: string;
};
