import { Nullable } from '@/typings/global';

type ColorType = {
  color: string;
};
type IconType = {
  icon: string;
  filename: string;
};
type ThumbnailType = {
  filename: string;
};
type LinkType = {
  url: string;
  email: boolean;
};

export type StoryblokType = {
  tag: string;
  _uid: string;
  class: string;
  style: string;
  headline: string;
  component: string;
  button_color?: ColorType;
  button_name?: string;
  button_text_color?: ColorType;
  button_width?: string;
  icon?: IconType;
  elements?: {
    _uid: string;
    component: string;
    space_card: string;
  }[];
  button_type?: string;
  button_link: string;
  Date: number | string;
  title: string;
  title_2?: string;
  description: string;
  thumbnail: ThumbnailType;
  body: any[];
  styles: string[];
  link: LinkType;
  question: string;
  answer: string;
  space_card: string;
  textarea: string;
  icon_title: string;
  hero_image?: {
    id: number;
    title?: string;
    alt?: string;
    name?: string;
    focus?: string;
    filename: string;
    copyright?: string;
    fieldtype?: string;
  };
  heroImage?: {
    id: number;
    alt?: string;
    name?: string;
    title?: string;
    filename?: string;
    copyright?: string;
    fieldtype?: string;
    focus?: string;
  };
  secondary_image?: {
    id: number;
    title?: string;
    alt?: string;
    name?: string;
    focus?: string;
    filename: string;
    copyright?: string;
    fieldtype?: string;
  };
  sub_title?: string;
  sub_title_2?: string;
  Image?: { filename: string };
  name?: string;
  width?: string;
  height?: string;

  imageAlt?: string;

  imageTitle?: string;
  icon_uil?: string;
};

export type StoryblokYouTubeBlockType = {
  video_url: string;
  description: Nullable<string>;
};
