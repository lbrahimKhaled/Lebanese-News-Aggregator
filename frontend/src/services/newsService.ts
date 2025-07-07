import defaultImage from '../assets/image.png';
import { News } from '../components/News';
import { Article, Story } from '../schema/news';
import { Mode, FetchNewsParams, APISource } from '../types/types';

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
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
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
      url: a.source_url,
    }));
    const uniqueSources = Array.from(
      new Map(sources.map(s => [s.name, s])).values()
    );
    const urls = (story.articles ?? []).map((a: Article) => ({ url: a.url }));
    return new News(
      story.title,
      story.summary || 'No summary available',
      story.language,
      story.image_url || defaultImage,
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

export interface EnrichedArticle {
  id: string;
  url: string;
  source_name: string;
  source_url?: string;
  publish_date: string;
  title: string;
}

export interface AggregatedClaim {
  uuid: string;
  text: string;
  article_ids: string[];
  claim_ids: string[];
  image_url: string | null;
  source_ids: string[];
  aggregator: string;
  created_at: string;
  articles: EnrichedArticle[];
}

export interface FilterParams {
  cutoff_date?: string;
  offset?: number;
  page_size?: number;
  sources_filter?: {
    filtering_type: 'contains_any' | 'contains_all' | 'contains_none';
    strings: string[];
  };
  search_query?: string;
}

export async function fetchAggregatedClaims(
  params: FilterParams
): Promise<AggregatedClaim[]> {
  const token = localStorage.getItem('authToken');
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
  };

  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  const response = await fetch(`${DOMAIN}/api/news/aggregated_claims`, {
    method: 'POST',
    headers,
    body: JSON.stringify(params),
  });

  if (!response.ok) {
    throw new Error('Failed to fetch aggregated claims');
  }

  const data = await response.json();
  return data.aggregated_claims;
}

export interface RawArticle {
  uuid: string;
  source_id: string;
  url: string;
  publish_date: string; // ISO 8601 string with timezone info (e.g., "2024-03-15T12:30:00+00:00")
  title: string;
  content: string;
  language: string;
  crawler: string;
  image_url?: string;
  source_name: string;
  source_url: string;
}

export interface RawArticleListResponse {
  articles: RawArticle[];
}

export async function fetchRawArticles(
  offset: number = 0,
  pageSize: number = 10,
  searchQuery?: string,
  sourcesFilter?: {
    filtering_type: 'contains_any' | 'contains_all' | 'contains_none';
    strings: string[];
  }
): Promise<RawArticle[]> {
  const url = `${DOMAIN}/api/news/articles`;
  const payload: Record<string, any> = {
    offset,
    page_size: pageSize,
  };

  if (searchQuery) {
    payload.search_query = searchQuery;
  }

  if (sourcesFilter && sourcesFilter.strings.length > 0) {
    payload.sources_filter = sourcesFilter;
  }

  const response = await fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    throw new Error('Failed to fetch raw articles');
  }

  const data: RawArticleListResponse = await response.json();
  return data.articles;
}

export async function fetchSources(): Promise<APISource[]> {
  const response = await fetch(`${DOMAIN}/api/news/sources`);
  if (!response.ok) {
    throw new Error('Failed to fetch sources');
  }
  const data = await response.json();
  return data.sources;
}
