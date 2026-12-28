import { getCollection } from 'astro:content';
const newest = (a: any, b: any) => b.data.date.valueOf() - a.data.date.valueOf();
// Drafts show in `npm run dev` and are left out of the published site
const live = (e: any) => import.meta.env.DEV || !e.data.draft;
export const allInsights = async () => (await getCollection('insights', live)).sort(newest);
export const allPosts = async () => (await getCollection('blog', live)).sort(newest);
