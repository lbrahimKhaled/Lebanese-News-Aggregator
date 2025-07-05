import { useEffect, useRef, useState } from 'react';
import {
    Box,
    CircularProgress,
    Card,
    CardContent,
    Typography,
    Link,
    Collapse,
    IconButton,
    Divider,
    Chip,
    Stack,
} from '@mui/material';
import {
    ExpandMore as ExpandMoreIcon,
    ExpandLess as ExpandLessIcon,
} from '@mui/icons-material';
import FilterSidebar from './FilterSidebar';
import { fetchAggregatedClaims, AggregatedClaim } from '../services/newsService';
import { Mode } from '../types/types';
import defaultImage from '../assets/image.png';

interface AggregatedClaimsStackProps {
    language: string;
    searchQuery: string;
}

export default function AggregatedClaimsStack({ language, searchQuery }: AggregatedClaimsStackProps) {
    const [claims, setClaims] = useState<AggregatedClaim[]>([]);
    const [offset, setOffset] = useState(0);
    const [loading, setLoading] = useState(false);
    const [hasMore, setHasMore] = useState(true);
    const [expandedClaims, setExpandedClaims] = useState<Set<string>>(new Set());

    // Applied filters
    const [appliedSources, setAppliedSources] = useState<string[]>([]);
    const [appliedSourceMode, setAppliedSourceMode] = useState<Mode>('contains_any');

    // Draft filters
    const [draftSources, setDraftSources] = useState<string[]>([]);
    const [draftSourceMode, setDraftSourceMode] = useState<Mode>('contains_any');

    const pageSize = 10;
    const observerRef = useRef<HTMLDivElement | null>(null);
    const didInitialFetch = useRef(false);

    const loadClaims = async (
        sources: string[],
        sourceMode: Mode,
        offsetOverride?: number,
        query?: string
    ) => {
        setLoading(true);
        const currentOffset = offsetOverride ?? offset;
        const fetched = await fetchAggregatedClaims({
            sources_filter: sources.length > 0 ? {
                filtering_type: sourceMode,
                strings: sources
            } : undefined,
            cutoff_date: new Date().toISOString(),
            offset: currentOffset,
            page_size: pageSize,
            search_query: query || '',
        });

        if (offsetOverride === 0) {
            setClaims(fetched);
        } else {
            setClaims(prev => [...prev, ...fetched]);
        }

        setHasMore(fetched.length >= pageSize);
        setOffset(currentOffset + fetched.length);
        setLoading(false);
    };

    // 1) Initial load on mount (includes initial searchQuery)
    useEffect(() => {
        if (!didInitialFetch.current) {
            loadClaims([], 'contains_any', 0, searchQuery);
            didInitialFetch.current = true;
        }
    }, []);

    // 2) Re-load whenever the searchQuery changes
    useEffect(() => {
        if (didInitialFetch.current) {
            setOffset(0);
            loadClaims(
                appliedSources,
                appliedSourceMode,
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
                    loadClaims(
                        appliedSources,
                        appliedSourceMode,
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
        hasMore,
        loading,
        searchQuery,
    ]);

    const handleApply = async () => {
        setLoading(true);
        await loadClaims(
            draftSources,
            draftSourceMode,
            0,
            searchQuery
        );
        setAppliedSources(draftSources);
        setAppliedSourceMode(draftSourceMode);
        setLoading(false);
    };

    const handleClearAll = async () => {
        setDraftSources([]);
        setDraftSourceMode('contains_any');

        setAppliedSources([]);
        setAppliedSourceMode('contains_any');

        setOffset(0);
        await loadClaims([], 'contains_any', 0, searchQuery);
    };

    const toggleClaimExpansion = (claimId: string) => {
        setExpandedClaims(prev => {
            const newSet = new Set(prev);
            if (newSet.has(claimId)) {
                newSet.delete(claimId);
            } else {
                newSet.add(claimId);
            }
            return newSet;
        });
    };

    const formatDate = (date: string) => {
        try {
            const dateObj = new Date(date);
            if (isNaN(dateObj.getTime())) {
                return language === 'ar' ? 'تاريخ غير صالح' : 'Invalid date';
            }
            const options: Intl.DateTimeFormatOptions = {
                year: 'numeric',
                month: 'long',
                day: 'numeric',
                hour: 'numeric',
                minute: 'numeric',
                hour12: true,
                timeZoneName: 'short'
            };
            return new Intl.DateTimeFormat(language === 'ar' ? 'ar-AE' : 'en-US', options).format(dateObj);
        } catch (error) {
            console.error('Error formatting date:', error);
            return language === 'ar' ? 'تاريخ غير صالح' : 'Invalid date';
        }
    };

    if (!claims.length && loading) {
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
            <FilterSidebar
                draftSources={draftSources}
                draftSourceMode={draftSourceMode}
                draftTopics={[]}
                draftTopicMode="contains_any"
                setDraftSources={setDraftSources}
                setDraftSourceMode={setDraftSourceMode}
                setDraftTopics={() => { }}
                setDraftTopicMode={() => { }}
                onClearAll={handleClearAll}
                onApply={handleApply}
            />

            <Box sx={{ width: '100%', maxWidth: 1200, position: 'relative' }}>
                {claims.map((claim, idx) => (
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
                                    {/* Left section - Main claim content */}
                                    <Box sx={{ flex: 1 }}>
                                        <Box sx={{ display: 'flex', alignItems: 'flex-start', mb: 3, gap: 1 }}>
                                            <Typography
                                                variant="h5"
                                                sx={{
                                                    flex: 1,
                                                    color: 'text.primary',
                                                    fontSize: { xs: '1.25rem', sm: '1.5rem' },
                                                    fontWeight: 500,
                                                    lineHeight: 1.4,
                                                    mb: 2,
                                                }}
                                            >
                                                {claim.text}
                                            </Typography>
                                            <Box sx={{ display: 'flex', gap: 1, flexShrink: 0 }}>
                                                <IconButton
                                                    onClick={() => toggleClaimExpansion(claim.uuid)}
                                                    size="small"
                                                >
                                                    {expandedClaims.has(claim.uuid) ? (
                                                        <ExpandLessIcon />
                                                    ) : (
                                                        <ExpandMoreIcon />
                                                    )}
                                                </IconButton>
                                            </Box>
                                        </Box>

                                        <Typography
                                            variant="subtitle2"
                                            color="text.secondary"
                                            sx={{
                                                display: 'block',
                                                mb: 3,
                                                fontStyle: 'italic'
                                            }}
                                        >
                                            {formatDate(claim.created_at)}
                                        </Typography>

                                        <Box sx={{ mb: 3 }}>
                                            <Stack direction="row" spacing={1} flexWrap="wrap" useFlexGap>
                                                {Array.from(new Set(claim.articles.map(article => article.source_name))).map((sourceName, idx) => (
                                                    <Chip
                                                        key={idx}
                                                        label={sourceName}
                                                        size="small"
                                                        sx={{
                                                            mb: 1,
                                                            backgroundColor: 'rgba(0, 0, 0, 0.04)',
                                                            '&:hover': {
                                                                backgroundColor: 'rgba(0, 0, 0, 0.08)',
                                                            }
                                                        }}
                                                    />
                                                ))}
                                            </Stack>
                                        </Box>

                                        <Collapse in={expandedClaims.has(claim.uuid)}>
                                            <Box sx={{ mt: 3 }}>
                                                <Divider sx={{ my: 3 }} />
                                                <Typography
                                                    variant="h6"
                                                    color="text.primary"
                                                    gutterBottom
                                                    sx={{ mb: 2 }}
                                                >
                                                    {language === 'ar' ? 'المصادر الداعمة' : 'Supporting Sources'}
                                                </Typography>
                                                <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
                                                    {claim.articles.map((article, articleIdx) => (
                                                        <Box
                                                            key={articleIdx}
                                                            sx={{
                                                                display: 'flex',
                                                                alignItems: 'flex-start',
                                                                gap: 2,
                                                                p: 2,
                                                                borderRadius: 2,
                                                                bgcolor: 'background.paper',
                                                                border: '1px solid',
                                                                borderColor: 'divider',
                                                                transition: 'all 0.2s',
                                                                '&:hover': {
                                                                    borderColor: 'primary.main',
                                                                    boxShadow: '0 2px 8px rgba(0,0,0,0.05)',
                                                                }
                                                            }}
                                                        >
                                                            <Box sx={{ flex: 1 }}>
                                                                <Link
                                                                    href={article.url}
                                                                    target="_blank"
                                                                    rel="noopener noreferrer"
                                                                    sx={{
                                                                        textDecoration: 'none',
                                                                        '&:hover': {
                                                                            textDecoration: 'underline',
                                                                        },
                                                                    }}
                                                                >
                                                                    <Typography
                                                                        variant="subtitle1"
                                                                        sx={{
                                                                            mb: 1,
                                                                            color: 'text.primary',
                                                                            fontWeight: 500
                                                                        }}
                                                                    >
                                                                        {article.title}
                                                                    </Typography>
                                                                </Link>
                                                                <Typography
                                                                    variant="body2"
                                                                    color="text.secondary"
                                                                    sx={{
                                                                        display: 'flex',
                                                                        alignItems: 'center',
                                                                        gap: 1
                                                                    }}
                                                                >
                                                                    <span>{article.source_name}</span>
                                                                    <span>•</span>
                                                                    <span>{formatDate(article.publish_date)}</span>
                                                                </Typography>
                                                            </Box>
                                                        </Box>
                                                    ))}
                                                </Box>
                                            </Box>
                                        </Collapse>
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
                                            src={claim.image_url || defaultImage}
                                            alt="Claim related image"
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
                        ? 'لا توجد المزيد من الادعاءات'
                        : 'No more claims available.'}
                </Box>
            )}
        </Box>
    );
} 