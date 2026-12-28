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

const insights = defineCollection({
  loader: glob({ pattern: '**/*.md', base: './src/content/insights' }),
  schema: z.object({
    ...base,
    // An interactive piece from src/pieces, shown above the text
    piece: z.enum(['biogenic-co2', 'e-ledger', 'bidding-zones']).optional(),
    // Small picture in the list
    mini: z.enum(['bars', 'ledger', 'zones']).optional(),
  }),
});

const blog = defineCollection({
  loader: glob({ pattern: '**/*.md', base: './src/content/blog' }),
  schema: z.object(base),
});

export const collections = { insights, blog };
