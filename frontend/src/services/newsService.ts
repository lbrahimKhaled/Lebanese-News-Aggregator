import defaultImage from '../assets/image.png';
import { News } from '../components/News';
import { Article, Story } from '../schema/news';
import { Mode, FetchNewsParams } from '../types/types';

const DOMAIN = import.meta.env.VITE_API_URL;

const makeFilter = (
  items: string[],
  mode: Mode
): { filtering_type: string; strings: string[] } => {
  let filtering_type: string;
  if (mode === 'contains_none') {
    filtering_type = 'contains_none';
  } else if (mode === 'contains_all') {
    filtering_type = 'contains_all';
  } else {
    filtering_type = 'contains_any';
  }
  return { filtering_type, strings: items };
};

export const fetchNews = async ({
  sourceIds,
  sourceMode,
  labelStrings,
  labelMode,
  startTime,
  offset,
  pageSize,
  searchQuery // New UI BAHAA
}: FetchNewsParams): Promise<News[]> => {
  const url = `${DOMAIN}/api/news/stories`;
  const payload: Record<string, any> = {
    cutoff_date: startTime,
    offset,
    page_size: pageSize,
  };
   if (searchQuery) {
      payload.search_query = searchQuery; // New UI BAHAA
    }

  if (sourceIds.length) {
    payload.sources_filter = makeFilter(sourceIds, sourceMode);
  }
  if (labelStrings.length) {
    payload.labels_filter = makeFilter(labelStrings, labelMode);
  }

  const response = await fetch(url, {
    method:  'POST',
    headers: { 'Content-Type': 'application/json' },
    body:    JSON.stringify(payload),
  });
  if (!response.ok) throw new Error('Failed to fetch news');

  const data = await response.json();
  if (!Array.isArray(data.enriched_stories)) {
    console.error('Invalid response format:', data);
    return [];
  }

  return data.enriched_stories.map((story: Story) => {
    const sources = (story.articles ?? []).map((a: Article) => ({
      name: a.source_name,
      url:  a.source_url,
    }));
    const uniqueSources = Array.from(
      new Map(sources.map(s => [s.name, s])).values()
    );
    const urls = (story.articles ?? []).map((a: Article) => ({ url: a.url }));
    return new News(
      story.title,
      story.summary || 'No summary available',
      story.language,
      story.imageUrl || defaultImage,
      uniqueSources,
      urls,
      new Date(story.publish_date)
    );
  });
};

export async function fetchLabels(): Promise<string[]> {
  const res = await fetch(`${DOMAIN}/api/news/labels`);
  if (!res.ok) throw new Error('Failed to fetch labels');
  return res.json();
}
