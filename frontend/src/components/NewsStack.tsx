// src/components/NewsStack.tsx
import Box from "@mui/material/Box";
import CircularProgress from "@mui/material/CircularProgress";
import NewsCard from "./NewsCard";
import { fetchNews } from "../services/newsService";
import { useEffect, useRef, useState } from "react";
import Filter from "./Filter";

interface NewsStackProps {
  language: "en" | "ar";
  searchQuery: string; // New UI BAHAA
}

export default function NewsStack({ language, searchQuery }: NewsStackProps) {
  const [news, setNews] = useState<any[]>([]);
  const [offset, setOffset] = useState(0);
  const [loading, setLoading] = useState(false);
  const [hasMore, setHasMore] = useState(true);
  const [isFiltered, setIsFiltered] = useState(false);
  const [currentSources, setCurrentSources] = useState<string[]>([]); // ← array of selected

  const pageSize = 10;
  const startTime = new Date().toISOString();
  const observerRef = useRef<HTMLDivElement | null>(null);
  const didInitialFetch = useRef(false);

  const loadNews = async (
    sources: string[], // ← now array
    offsetOverride?: number,
    query?: string // New UI BAHAA
  ) => {
    setLoading(true);
    const currentOffset = offsetOverride ?? offset;
    const filteredNews = await fetchNews({
      sourceNames: sources,
      startTime,
      offset: currentOffset,
      pageSize,
      searchQuery: query || "", // New UI BAHAA
    });

    if (currentOffset === 0) {
      setNews(filteredNews);
    } else {
      setNews((prev) => [...prev, ...filteredNews]);
    }

    setHasMore(filteredNews.length >= pageSize);
    setOffset(currentOffset + filteredNews.length);
    setCurrentSources(sources);
    setIsFiltered(sources.length > 0);
    setLoading(false);
  };

  const clearFilter = async () => {
    setCurrentSources([]);
    setIsFiltered(false);
    setNews([]);
    setOffset(0);
    setHasMore(true);
    setLoading(true);

    const freshNews = await fetchNews({
      startTime: startTime,
      offset: 0,
      pageSize: pageSize,
      sourceNames: [],
      searchQuery,
    }); // New UI BAHAA
    setNews(freshNews);
    setOffset(pageSize);
    setLoading(false);
  };

  useEffect(() => {
    if (!didInitialFetch.current && !isFiltered) {
      loadNews([], 0, searchQuery); // New UI BAHAA
      didInitialFetch.current = true;
    }
  }, [isFiltered]);

  useEffect(() => {
    const observer = new IntersectionObserver(
      ([entry]) => {
        if (entry.isIntersecting && hasMore && !loading) {
          loadNews(currentSources);
        }
      },
      { threshold: 1.0 }
    );
    const target = observerRef.current;
    if (target) observer.observe(target);
    return () => {
      if (target) observer.unobserve(target);
    };
  }, [observerRef.current, loading, hasMore, isFiltered, currentSources]);

  useEffect(() => {
    loadNews(currentSources, 0, searchQuery);
  }, [searchQuery]);
  // New UI BAHAA
  if (!news.length && loading) return <p>Loading news...</p>;
  if (!news.length && !loading) return <p>No news available</p>;
  if (!news.length && loading) {
    return (
      <Box
        sx={{ display: "flex", justifyContent: "center", width: "100%", mt: 4 }}
      >
        <CircularProgress />
      </Box>
    );
  }

  return (
    <Box
      sx={{
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        justifyContent: "center",
        width: "90vw",
        maxWidth: "100%",
        padding: { xs: 1, sm: 2, md: 3 },
        direction: language === "ar" ? "rtl" : "ltr",
        margin: "0 auto",
        boxSizing: "border-box",
      }}
    >
      <Filter
        onFilter={(sources) => loadNews(sources, 0)}
        onClear={clearFilter}
      />

      {news.map((newsItem, idx) => (
        <Box
          key={idx}
          sx={{
            width: "100%",
            maxWidth: 1200,
            mb: 4,
            display: "flex",
            justifyContent: "center",
          }}
        >
          <NewsCard newsItem={newsItem} language={language} />
        </Box>
      ))}

      <div ref={observerRef} style={{ height: "1px" }} />

      {loading && (
        <Box
          sx={{
            display: "flex",
            justifyContent: "center",
            width: "100%",
            my: 2,
          }}
        >
          <CircularProgress size={30} />
        </Box>
      )}

      {!hasMore && !loading && (
        <Box
          sx={{
            width: "100%",
            textAlign: "center",
            direction: language === "ar" ? "rtl" : "ltr",
          }}
        >
          <p>
            {language === "ar"
              ? "لا توجد المزيد من الأخبار"
              : "No more stories available."}
          </p>
        </Box>
      )}
    </Box>
  );
}
