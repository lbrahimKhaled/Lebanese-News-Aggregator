// src/components/NewsStack.tsx
import { useEffect, useRef, useState } from 'react';
import { Box, CircularProgress } from '@mui/material';
import NewsCard from './NewsCard';
import FilterSidebar from './FilterSidebar';
import { fetchNews } from '../services/newsService';
import { Mode, NewsStackProps } from '../types/types';

export default function NewsStack({ language, searchQuery }: NewsStackProps) {
  const [news, setNews] = useState<any[]>([]);
  const [offset, setOffset] = useState(0);
  const [loading, setLoading] = useState(false);
  const [hasMore, setHasMore] = useState(true);
  const [isFiltered, setIsFiltered] = useState(false);
  const [currentSources, setCurrentSources] = useState<string[]>([]);
  const [initialSources, setInitialSources] = useState<string[]>([]);
  
  // Applied filters
  const [appliedSources,    setAppliedSources]    = useState<string[]>([]);
  const [appliedSourceMode, setAppliedSourceMode] = useState<Mode>('contains_any');
  const [appliedTopics,     setAppliedTopics]     = useState<string[]>([]);
  const [appliedTopicMode,  setAppliedTopicMode]  = useState<Mode>('contains_any');

  // Draft filters
  const [draftSources,    setDraftSources]    = useState<string[]>([]);
  const [draftSourceMode, setDraftSourceMode] = useState<Mode>('contains_any');
  const [draftTopics,     setDraftTopics]     = useState<string[]>([]);
  const [draftTopicMode,  setDraftTopicMode]  = useState<Mode>('contains_any');
  const pageSize = 10;
  const startTime = new Date().toISOString();
  const observerRef = useRef<HTMLDivElement | null>(null);
  const didInitialFetch = useRef(false);

 const loadNews = async (
    sources: string[],
    sourceMode: Mode,
    topics: string[],
    topicMode: Mode,
    offsetOverride?: number,
    query?: string
  ) => {
    setLoading(true);
    const currentOffset = offsetOverride ?? offset;
    const fetched = await fetchNews({
      sourceIds:    sources,
      sourceMode,
      labelStrings: topics,
      labelMode:    topicMode,
      startTime,
      offset:       currentOffset,
      pageSize,
      searchQuery:  query || '',
    });

    if (offsetOverride === 0) {
      setNews(fetched);
    } else {
      setNews(prev => [...prev, ...fetched]);
    }

    setHasMore(fetched.length >= pageSize);
    setOffset(currentOffset + fetched.length);
    setLoading(false);
  };

 // 1) Initial load on mount (includes initial searchQuery)
  useEffect(() => {
    if (!didInitialFetch.current) {
      loadNews([], 'contains_any', [], 'contains_any', 0, searchQuery);
      didInitialFetch.current = true;
    }
  }, []);

  // 2) Re-load whenever the searchQuery changes
  useEffect(() => {
    if (didInitialFetch.current) {
      setOffset(0);
      loadNews(
        appliedSources,
        appliedSourceMode,
        appliedTopics,
        appliedTopicMode,
        0,
        searchQuery
      );
    }
  }, [searchQuery]);

  // infinite-scroll, now watching searchQuery too
  useEffect(() => {
    const obs = new IntersectionObserver(
      ([entry]) => {
        if (entry.isIntersecting && hasMore && !loading) {
          loadNews(
            appliedSources,
            appliedSourceMode,
            appliedTopics,
            appliedTopicMode,
            undefined,
            searchQuery
          );
        }
      },
      { threshold: 1.0 }
    );
    if (observerRef.current) obs.observe(observerRef.current);
    return () => {
      if (observerRef.current) obs.unobserve(observerRef.current);
    };
  }, [
    appliedSources,
    appliedSourceMode,
    appliedTopics,
    appliedTopicMode,
    hasMore,
    loading,
    searchQuery,
  ]);

 const handleApply = async () => {
    setLoading(true);
    await loadNews(
      draftSources,
      draftSourceMode,
      draftTopics,
      draftTopicMode,
      0,
      searchQuery
    );
    setAppliedSources(draftSources);
    setAppliedSourceMode(draftSourceMode);
    setAppliedTopics(draftTopics);
    setAppliedTopicMode(draftTopicMode);
    setLoading(false);
  };

  const handleClearAll = async () => {
    setDraftSources([]);
    setDraftSourceMode('contains_any');
    setDraftTopics([]);
    setDraftTopicMode('contains_any');

    setAppliedSources([]);
    setAppliedSourceMode('contains_any');
    setAppliedTopics([]);
    setAppliedTopicMode('contains_any');

    setOffset(0);
    await loadNews([], 'contains_any', [], 'contains_any', 0, searchQuery);
  };

  if (!news.length && loading) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', mt: 4 }}>
        <CircularProgress />
      </Box>
    );
  }

  return (
    <Box
      sx={{
        display:       'flex',
        flexDirection: 'column',
        alignItems:    'center',
        width:         '90vw',
        maxWidth:      '100%',
        p:             { xs: 1, sm: 2, md: 3 },
        direction:     language === 'ar' ? 'rtl' : 'ltr',
        mx:            'auto',
      }}
    >
      <FilterSidebar
        draftSources       ={draftSources}
        draftSourceMode    ={draftSourceMode}
        draftTopics        ={draftTopics}
        draftTopicMode     ={draftTopicMode}
        setDraftSources    ={setDraftSources}
        setDraftSourceMode ={setDraftSourceMode}
        setDraftTopics     ={setDraftTopics}
        setDraftTopicMode  ={setDraftTopicMode}
        onClearAll         ={handleClearAll}
        onApply            ={handleApply}
      />

      {news.map((item, idx) => (
        <Box
          key={idx}
          sx={{
            width:    '100%',
            maxWidth: 1200,
            mb:       4,
          }}
        >
          <NewsCard newsItem={item} language={language} />
        </Box>
      ))}

      <div ref={observerRef} style={{ height: 1 }} />

      {loading && (
        <Box sx={{ display: 'flex', justifyContent: 'center', my: 2 }}>
          <CircularProgress size={30} />
        </Box>
      )}

      {!hasMore && !loading && (
        <Box sx={{ textAlign: 'center', mt: 2 }}>
          {language === 'ar'
            ? 'لا توجد المزيد من الأخبار'
            : 'No more stories available.'}
        </Box>
      )}
    </Box>
  );
}