import { useEffect, useRef, useState } from 'react';
import {
    Box,
    CircularProgress,
    Card,
    CardContent,
    Typography,
    Link,
    IconButton,
    Chip,
} from '@mui/material';
import {
    ExpandMore as ExpandMoreIcon,
    ExpandLess as ExpandLessIcon,
} from '@mui/icons-material';
import { fetchRawArticles, RawArticle } from '../services/newsService';
import { formatDateWithTimezone } from '../utils/dateUtils';
import { Mode } from '../types/types';
import RawArticlesFilters from './RawArticlesFilters';
import defaultImage from '../assets/image.png';

interface RawArticlesStackProps {
    language: 'en' | 'ar';
}

const getMainWebsiteUrl = (url: string): string => {
    try {
        const urlObj = new URL(url);
        return `https://${urlObj.hostname}`;
    } catch {
        return url;
    }
};

const ensureHttps = (url: string): string => {
    if (!url) return defaultImage;
    if (url.startsWith('http://')) {
        return url.replace('http://', 'https://');
    }
    if (!url.startsWith('https://')) {
        return `https://${url}`;
    }
    return url;
};

export default function RawArticlesStack({ language }: RawArticlesStackProps) {
    const [articles, setArticles] = useState<RawArticle[]>([]);
    const [offset, setOffset] = useState(0);
    const [loading, setLoading] = useState(false);
    const [hasMore, setHasMore] = useState(true);
    const [expandedArticles, setExpandedArticles] = useState<Set<string>>(new Set());

    // Filter state
    const [searchQuery, setSearchQuery] = useState('');
    const [selectedSources, setSelectedSources] = useState<string[]>([]);
    const [sourceMode, setSourceMode] = useState<Mode>('contains_any');

    // Applied filters (what's actually being used for API calls)
    const [appliedSearchQuery, setAppliedSearchQuery] = useState('');
    const [appliedSources, setAppliedSources] = useState<string[]>([]);
    const [appliedSourceMode, setAppliedSourceMode] = useState<Mode>('contains_any');

    const pageSize = 10;
    const observerRef = useRef<HTMLDivElement | null>(null);
    const didInitialFetch = useRef(false);
    const previousAppliedFilters = useRef<{ search: string; sources: string[]; mode: Mode }>({
        search: appliedSearchQuery,
        sources: appliedSources,
        mode: appliedSourceMode,
    });

    const loadArticles = async (offsetOverride?: number) => {
        setLoading(true);
        const currentOffset = offsetOverride ?? offset;

        const sourcesFilter = appliedSources.length > 0 ? {
            filtering_type: appliedSourceMode,
            strings: appliedSources,
        } : undefined;

        const fetched = await fetchRawArticles(
            currentOffset,
            pageSize,
            appliedSearchQuery || undefined,
            sourcesFilter
        );

        if (offsetOverride === 0) {
            setArticles(fetched);
        } else {
            setArticles(prev => [...prev, ...fetched]);
        }

        setHasMore(fetched.length >= pageSize);
        setOffset(currentOffset + fetched.length);
        setLoading(false);
    };

    const handleApplyFilters = () => {
        setAppliedSearchQuery(searchQuery);
        setAppliedSources(selectedSources);
        setAppliedSourceMode(sourceMode);
    };

    const handleClearFilters = () => {
        setSearchQuery('');
        setSelectedSources([]);
        setSourceMode('contains_any');
        setAppliedSearchQuery('');
        setAppliedSources([]);
        setAppliedSourceMode('contains_any');
    };

    // Initial load on mount
    useEffect(() => {
        if (!didInitialFetch.current) {
            loadArticles(0);
            didInitialFetch.current = true;
            previousAppliedFilters.current = {
                search: appliedSearchQuery,
                sources: appliedSources,
                mode: appliedSourceMode,
            };
        }
    }, []);

    // Re-load whenever the applied filters change
    useEffect(() => {
        if (didInitialFetch.current) {
            const currentFilters = {
                search: appliedSearchQuery,
                sources: appliedSources,
                mode: appliedSourceMode,
            };

            const filtersChanged =
                previousAppliedFilters.current.search !== currentFilters.search ||
                JSON.stringify(previousAppliedFilters.current.sources) !== JSON.stringify(currentFilters.sources) ||
                previousAppliedFilters.current.mode !== currentFilters.mode;

            if (filtersChanged) {
                setOffset(0);
                loadArticles(0);
                previousAppliedFilters.current = currentFilters;
            }
        }
    }, [appliedSearchQuery, appliedSources, appliedSourceMode]);

    // Infinite scroll
    useEffect(() => {
        const obs = new IntersectionObserver(
            ([entry]) => {
                if (entry.isIntersecting && hasMore && !loading) {
                    loadArticles();
                }
            },
            { threshold: 1.0 }
        );
        if (observerRef.current) obs.observe(observerRef.current);
        return () => {
            if (observerRef.current) obs.unobserve(observerRef.current);
        };
    }, [hasMore, loading]);

    const toggleArticleExpansion = (articleId: string) => {
        setExpandedArticles(prev => {
            const newSet = new Set(prev);
            if (newSet.has(articleId)) {
                newSet.delete(articleId);
            } else {
                newSet.add(articleId);
            }
            return newSet;
        });
    };

    if (!articles.length && loading) {
        return (
            <Box sx={{
                display: 'flex',
                justifyContent: 'center',
                alignItems: 'center',
                minHeight: '50vh',
                width: '100%'
            }}>
                <CircularProgress />
            </Box>
        );
    }

    return (
        <Box
            sx={{
                display: 'flex',
                flexDirection: 'column',
                alignItems: 'center',
                width: '90vw',
                maxWidth: '100%',
                p: { xs: 1, sm: 2, md: 3 },
                direction: language === 'ar' ? 'rtl' : 'ltr',
                mx: 'auto',
                gap: 3,
            }}
        >
            {/* Filters */}
            <Box sx={{ width: '100%', maxWidth: 1200 }}>
                <RawArticlesFilters
                    language={language}
                    searchQuery={searchQuery}
                    setSearchQuery={setSearchQuery}
                    selectedSources={selectedSources}
                    setSelectedSources={setSelectedSources}
                    sourceMode={sourceMode}
                    setSourceMode={setSourceMode}
                    onApplyFilters={handleApplyFilters}
                    onClearFilters={handleClearFilters}
                />
            </Box>

            {/* Articles */}
            <Box sx={{ width: '100%', maxWidth: 1200, position: 'relative' }}>
                {articles.length === 0 && !loading && (
                    <Box
                        sx={{
                            display: 'flex',
                            flexDirection: 'column',
                            alignItems: 'center',
                            justifyContent: 'center',
                            py: 8,
                            textAlign: 'center',
                        }}
                    >
                        <Typography
                            variant="h6"
                            sx={{
                                color: 'text.secondary',
                                mb: 1,
                            }}
                        >
                            {language === 'ar' ? 'لا توجد مقالات' : 'No articles found'}
                        </Typography>
                        <Typography
                            variant="body2"
                            sx={{
                                color: 'text.disabled',
                                maxWidth: 400,
                            }}
                        >
                            {language === 'ar'
                                ? 'جرب تغيير الفلاتر أو البحث عن شيء آخر'
                                : 'Try adjusting your filters or search for something else'
                            }
                        </Typography>
                    </Box>
                )}

                {articles.map((article, idx) => (
                    <Box
                        key={idx}
                        sx={{
                            position: 'relative',
                            mb: { xs: 3, sm: 4 },
                        }}
                    >
                        <Card
                            sx={{
                                width: '100%',
                                transition: 'box-shadow 0.2s ease',
                                '&:hover': {
                                    boxShadow: '0 4px 20px rgba(0,0,0,0.1)',
                                },
                                borderRadius: 2,
                                boxShadow: '0 2px 8px rgba(0,0,0,0.06)',
                            }}
                        >
                            <CardContent sx={{ p: { xs: 3, sm: 4 } }}>
                                <Box sx={{ display: 'flex', flexDirection: { xs: 'column', md: 'row' }, gap: { xs: 3, md: 4 } }}>
                                    {/* Left section - Main article content */}
                                    <Box sx={{ flex: 1 }}>
                                        <Box sx={{ display: 'flex', alignItems: 'flex-start', mb: 3, gap: 1 }}>
                                            <Link
                                                href={article.url}
                                                target="_blank"
                                                rel="noopener noreferrer"
                                                sx={{
                                                    textDecoration: 'none',
                                                    color: 'inherit',
                                                    flex: 1,
                                                    '&:hover': {
                                                        textDecoration: 'underline',
                                                    },
                                                }}
                                            >
                                                <Typography
                                                    variant="h5"
                                                    sx={{
                                                        color: 'text.primary',
                                                        fontSize: { xs: '1.25rem', sm: '1.5rem' },
                                                        fontWeight: 500,
                                                        lineHeight: 1.4,
                                                        mb: 2,
                                                        cursor: 'pointer',
                                                    }}
                                                >
                                                    {article.title || 'Untitled'}
                                                </Typography>
                                            </Link>
                                            <Box sx={{ display: 'flex', gap: 1, flexShrink: 0 }}>
                                                <IconButton
                                                    onClick={() => toggleArticleExpansion(article.uuid)}
                                                    size="small"
                                                >
                                                    {expandedArticles.has(article.uuid) ? (
                                                        <ExpandLessIcon />
                                                    ) : (
                                                        <ExpandMoreIcon />
                                                    )}
                                                </IconButton>
                                            </Box>
                                        </Box>

                                        <Box sx={{ display: 'flex', alignItems: 'center', mb: 3, gap: 1.5, flexWrap: 'wrap' }}>
                                            <Typography
                                                variant="subtitle2"
                                                color="text.secondary"
                                                sx={{
                                                    fontStyle: 'italic',
                                                    fontSize: '0.875rem'
                                                }}
                                            >
                                                {formatDateWithTimezone(article.publish_date)}
                                            </Typography>

                                            <Box
                                                sx={{
                                                    width: '4px',
                                                    height: '4px',
                                                    borderRadius: '50%',
                                                    backgroundColor: 'text.disabled',
                                                    flexShrink: 0
                                                }}
                                            />

                                            <Chip
                                                label={article.source_name || 'Unknown Source'}
                                                size="small"
                                                onClick={() => window.open(getMainWebsiteUrl(article.url), '_blank', 'noopener,noreferrer')}
                                                sx={{
                                                    backgroundColor: 'primary.light',
                                                    color: 'white',
                                                    cursor: 'pointer',
                                                    fontSize: '0.75rem',
                                                    height: '24px',
                                                    '&:hover': {
                                                        backgroundColor: 'primary.main',
                                                    }
                                                }}
                                            />
                                        </Box>

                                        {/* Article content preview */}
                                        <Typography
                                            variant="body1"
                                            sx={{
                                                lineHeight: 1.6,
                                                color: 'text.secondary',
                                                mb: 2,
                                                display: '-webkit-box',
                                                WebkitLineClamp: expandedArticles.has(article.uuid) ? 'unset' : 3,
                                                WebkitBoxOrient: 'vertical',
                                                overflow: 'hidden',
                                                textOverflow: 'ellipsis',
                                            }}
                                        >
                                            {article.content || 'No content available'}
                                        </Typography>

                                        {/* Read more/less button */}
                                        {article.content && article.content.length > 200 && (
                                            <Typography
                                                variant="body2"
                                                color="primary"
                                                onClick={() => toggleArticleExpansion(article.uuid)}
                                                sx={{
                                                    cursor: 'pointer',
                                                    fontWeight: 500,
                                                    '&:hover': {
                                                        textDecoration: 'underline',
                                                    },
                                                    mb: 2,
                                                }}
                                            >
                                                {expandedArticles.has(article.uuid)
                                                    ? (language === 'ar' ? 'عرض أقل' : 'Show Less')
                                                    : (language === 'ar' ? 'اقرأ المزيد' : 'Read More')}
                                            </Typography>
                                        )}
                                    </Box>

                                    {/* Right section - Image */}
                                    <Box
                                        sx={{
                                            width: { xs: '100%', md: 280 },
                                            height: { xs: 200, md: 240 },
                                            flexShrink: 0,
                                            borderRadius: 2,
                                            overflow: 'hidden',
                                            boxShadow: '0 2px 8px rgba(0,0,0,0.1)',
                                        }}
                                    >
                                        <Box
                                            component="img"
                                            src={article.image_url ? ensureHttps(article.image_url) : defaultImage}
                                            alt={article.title || 'Article Image'}
                                            sx={{
                                                width: '100%',
                                                height: '100%',
                                                objectFit: 'cover',
                                                transition: 'transform 0.2s ease',
                                                '&:hover': {
                                                    transform: 'scale(1.02)',
                                                }
                                            }}
                                            onError={(e) => {
                                                const target = e.target as HTMLImageElement;
                                                target.src = defaultImage;
                                            }}
                                        />
                                    </Box>
                                </Box>
                            </CardContent>
                        </Card>
                    </Box>
                ))}
            </Box>

            <div ref={observerRef} style={{ height: 1 }} />

            {loading && (
                <Box sx={{ display: 'flex', justifyContent: 'center', my: 2 }}>
                    <CircularProgress size={30} />
                </Box>
            )}

            {!hasMore && !loading && articles.length > 0 && (
                <Box sx={{ textAlign: 'center', mt: 2, py: 3 }}>
                    <Typography
                        variant="body2"
                        sx={{
                            color: 'text.secondary',
                            fontStyle: 'italic',
                        }}
                    >
                        {language === 'ar'
                            ? 'لا توجد المزيد من المقالات'
                            : 'No more articles available.'}
                    </Typography>
                </Box>
            )}
        </Box>
    );
} 