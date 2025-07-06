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
import defaultImage from '../assets/image.png';

interface RawArticlesStackProps {
    language: 'en' | 'ar';
    searchQuery?: string;
}

const formatDate = (date: Date | string | undefined): string => {
    if (!date) return '';
    try {
        const dateObj = typeof date === 'string' ? new Date(date) : date;
        if (isNaN(dateObj.getTime())) return '';
        const options: Intl.DateTimeFormatOptions = {
            year: 'numeric',
            month: 'long',
            day: 'numeric',
            hour: 'numeric',
            minute: 'numeric',
            hour12: true,
            timeZoneName: 'short'
        };
        return new Intl.DateTimeFormat('en-US', options).format(dateObj);
    } catch {
        return '';
    }
};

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

export default function RawArticlesStack({ language, searchQuery }: RawArticlesStackProps) {
    const [articles, setArticles] = useState<RawArticle[]>([]);
    const [offset, setOffset] = useState(0);
    const [loading, setLoading] = useState(false);
    const [hasMore, setHasMore] = useState(true);
    const [expandedArticles, setExpandedArticles] = useState<Set<string>>(new Set());
    const pageSize = 10;
    const observerRef = useRef<HTMLDivElement | null>(null);
    const didInitialFetch = useRef(false);
    const previousSearchQuery = useRef<string | undefined>(searchQuery);

    const loadArticles = async (offsetOverride?: number, query?: string) => {
        setLoading(true);
        const currentOffset = offsetOverride ?? offset;
        const fetched = await fetchRawArticles(currentOffset, pageSize, query || '');

        if (offsetOverride === 0) {
            setArticles(fetched);
        } else {
            setArticles(prev => [...prev, ...fetched]);
        }

        setHasMore(fetched.length >= pageSize);
        setOffset(currentOffset + fetched.length);
        setLoading(false);
    };

    // Initial load on mount
    useEffect(() => {
        if (!didInitialFetch.current) {
            loadArticles(0, searchQuery);
            didInitialFetch.current = true;
            previousSearchQuery.current = searchQuery;
        }
    }, []);

    // Re-load whenever the searchQuery changes (but not on initial mount)
    useEffect(() => {
        if (didInitialFetch.current && previousSearchQuery.current !== searchQuery) {
            setOffset(0);
            loadArticles(0, searchQuery);
            previousSearchQuery.current = searchQuery;
        }
    }, [searchQuery]);

    // Infinite scroll
    useEffect(() => {
        const obs = new IntersectionObserver(
            ([entry]) => {
                if (entry.isIntersecting && hasMore && !loading) {
                    loadArticles(undefined, searchQuery);
                }
            },
            { threshold: 1.0 }
        );
        if (observerRef.current) obs.observe(observerRef.current);
        return () => {
            if (observerRef.current) obs.unobserve(observerRef.current);
        };
    }, [hasMore, loading, searchQuery]);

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
            }}
        >
            <Box sx={{ width: '100%', maxWidth: 1200, position: 'relative' }}>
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
                                transition: 'transform 0.2s',
                                '&:hover': {
                                    transform: 'translateY(-2px)',
                                },
                                borderRadius: 2,
                                boxShadow: '0 4px 12px rgba(0,0,0,0.05)',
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
                                                {formatDate(article.publish_date)}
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
                                                    backgroundColor: 'rgba(0, 0, 0, 0.04)',
                                                    cursor: 'pointer',
                                                    fontSize: '0.75rem',
                                                    height: '24px',
                                                    '&:hover': {
                                                        backgroundColor: 'rgba(0, 0, 0, 0.08)',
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
                                            boxShadow: '0 4px 12px rgba(0,0,0,0.1)',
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
                                                transition: 'transform 0.3s',
                                                '&:hover': {
                                                    transform: 'scale(1.05)',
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

            {!hasMore && !loading && (
                <Box sx={{ textAlign: 'center', mt: 2 }}>
                    {language === 'ar'
                        ? 'لا توجد المزيد من المقالات'
                        : 'No more articles available.'}
                </Box>
            )}
        </Box>
    );
} 