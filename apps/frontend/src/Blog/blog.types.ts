import { Nullable } from '@/typings/global';

type StoryImageType = {
  alt: string;
  src: string;
};

export type StoryType = {
  image: StoryImageType;
  title: string;
  date: string;
  link: string;
};

type BlockType = {
  class: string;
  component: string;
  headline: string;
  style: string;
  tag: string;
  _uid: string;
};

type MetaDataType = {
  description: string;
  plugin: string;
  title: string;
  _uid: string;
};

type ThumbnailType = {
  alt: string;
  copyright: string;
  fieldtype: string;
  filename: string;
  focus: Nullable<string>;
  id: number;
  name: string;
  title: string;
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

export type BlogArticleType = {
  alternates: Record<string, unknown>[];
  content: ContentType;
  created_at: string;
  default_full_slug: string;
  first_published_at: string;
  full_slug: string;
  group_id: string;
  id: number;
  is_startpage: boolean;
  lang: string;
  meta_data: Nullable<Record<string, unknown>>;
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
