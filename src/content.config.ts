import { defineCollection } from 'astro:content';
import { glob } from 'astro/loaders';
import { z } from 'astro/zod';

const base = {
  title: z.string(),
  summary: z.string(),
  date: z.coerce.date(),
  updated: z.coerce.date().optional(),
  lang: z.enum(['en', 'sv']).default('en'),
  draft: z.boolean().default(false),
};

// One folder per insight. The folder name is its id and its address: /insights/<id>/
const insights = defineCollection({
  loader: glob({ pattern: '*/index.md', base: './src/content/insights' }),
  schema: z.object({
    ...base,
    // true: the interactive part shows its own title and introduction
    ownTitle: z.boolean().default(false),
  }),
});

const blog = defineCollection({
  loader: glob({ pattern: '**/*.md', base: './src/content/blog' }),
  schema: z.object(base),
});

export const collections = { insights, blog };
