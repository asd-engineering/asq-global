const RichTextResolver = require('storyblok-js-client/dist/richTextResolver');
const MySchema = require('storyblok-js-client/dist/schema');

interface HeadingNode {
  attrs: {
    level: number;
  };
  content: {
    marks: {
      type: string;
      attrs: any;
    }[];
  }[];
}

MySchema.nodes.heading = function (node: HeadingNode): { tag: any } {
  let attrs: any = {};

  if (
    node.content &&
    node.content.length === 1 &&
    node.content[0].marks &&
    node.content[0].marks.length === 1 &&
    node.content[0].marks[0].type === 'styled'
  ) {
    attrs = node.content[0].marks[0].attrs;
    delete node.content[0].marks;
  }

  return {
    tag: [
      {
        tag: `h${node.attrs.level}`,
        attrs: attrs
      }
    ]
  };
};

export const rtResolver: RichTextResolver = new RichTextResolver(MySchema);
