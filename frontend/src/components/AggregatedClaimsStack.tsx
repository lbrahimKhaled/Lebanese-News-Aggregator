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
            <Box sx={{ display: 'flex', justifyContent: 'center', mt: 4 }}>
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
                            }}
                        >
                            <CardContent sx={{ p: { xs: 2, sm: 3 } }}>
                                <Box sx={{ display: 'flex', flexDirection: { xs: 'column', md: 'row' }, gap: { xs: 2, md: 3 } }}>
                                    {/* Left section - Main claim content */}
                                    <Box sx={{ flex: 1 }}>
                                        <Box sx={{ display: 'flex', alignItems: 'flex-start', mb: 2, gap: 1 }}>
                                            <Typography
                                                variant="h6"
                                                sx={{
                                                    flex: 1,
                                                    fontStyle: 'italic',
                                                    color: 'text.primary',
                                                    fontSize: { xs: '1rem', sm: '1.25rem' },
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
                                            variant="caption"
                                            color="text.secondary"
                                            sx={{ display: 'block', mb: 2 }}
                                        >
                                            {formatDate(claim.created_at)}
                                        </Typography>

                                        <Collapse in={expandedClaims.has(claim.uuid)}>
                                            <Box sx={{ mt: 2 }}>
                                                <Divider sx={{ my: 2 }} />
                                                <Typography variant="subtitle2" color="text.secondary" gutterBottom>
                                                    {language === 'ar' ? 'المصادر الداعمة' : 'Supporting Sources'}
                                                </Typography>
                                                <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
                                                    {claim.articles.map((article, articleIdx) => (
                                                        <Box
                                                            key={articleIdx}
                                                            sx={{
                                                                display: 'flex',
                                                                alignItems: 'center',
                                                                gap: 1,
                                                                p: 1,
                                                                borderRadius: 1,
                                                                bgcolor: 'background.paper',
                                                                border: '1px solid',
                                                                borderColor: 'divider',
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
                                                                    <Typography variant="body2">
                                                                        {article.title}
                                                                    </Typography>
                                                                </Link>
                                                                <Typography
                                                                    variant="caption"
                                                                    color="text.secondary"
                                                                >
                                                                    {article.source_name} • {formatDate(article.publish_date)}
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
                                            width: { xs: '100%', md: 200 },
                                            height: { xs: 120, md: 150 },
                                            flexShrink: 0,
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
                                                borderRadius: 1,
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