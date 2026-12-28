// Everything about you that appears on more than one page. Edit here.
export const site = {
  title: 'Zibaldone - by Johan Börje', // site name: top left, browser tabs, RSS
  insightsMenu: 'Claude Insights', // in the menu
  insightsHeading: 'Insights put together with Claude', // on the page
  name: 'Johan B',
  intro: 'This site serves as a repository of links to some insights I have produced with Claude to make sense of data and information mostly related to climate and energy.',
  description: 'Insights produced with Claude to make sense of data and information mostly related to climate and energy.',
  email: 'johan.borje@refficiency.se',
  github: 'https://github.com/jjborje',
};
export const langName: Record<string, string> = { en: 'English', sv: 'Svenska' };
export const fmtDate = (d: Date, lang = 'en') =>
  d.toLocaleDateString(lang === 'sv' ? 'sv-SE' : 'en-GB', { day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC' });
// Address within the site: link('/blog/') gives '/zibaldone/blog/'
export const link = (path: string) => import.meta.env.BASE_URL.replace(/\/$/, '') + path;
