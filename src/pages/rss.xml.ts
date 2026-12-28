import rss from '@astrojs/rss';
import { allInsights, allPosts } from '../list';
import { link, site } from '../site';
export async function GET(context: any) {
  const items = [
    ...(await allPosts()).map((e: any) => ({ e, base: 'blog' })),
    ...(await allInsights()).map((e: any) => ({ e, base: 'insights' })),
  ].sort((a, b) => b.e.data.date - a.e.data.date);
  return rss({
    title: site.title, description: site.description, site: new URL(link('/'), context.site),
    items: items.map(({ e, base }) => ({ title: e.data.title, description: e.data.summary, pubDate: e.data.date, link: link(`/${base}/${e.id}/`) })),
  });
}
