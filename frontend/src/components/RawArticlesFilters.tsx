import { useEffect, useState } from 'react';
import {
    Box,
    TextField,
    FormControl,
    Select,
    MenuItem,
    Chip,
    OutlinedInput,
    SelectChangeEvent,
    Typography,
    Button,
    Paper,
    IconButton,
    Divider,
    Collapse,
} from '@mui/material';
import {
    FilterList as FilterIcon,
    Clear as ClearIcon,
    ExpandMore as ExpandMoreIcon,
} from '@mui/icons-material';
import { fetchSources } from '../services/newsService';
import { Mode, APISource } from '../types/types';

interface RawArticlesFiltersProps {
    language: 'en' | 'ar';
    searchQuery: string;
    setSearchQuery: (query: string) => void;
    selectedSources: string[];
    setSelectedSources: (sources: string[]) => void;
    sourceMode: Mode;
    setSourceMode: (mode: Mode) => void;
    onApplyFilters: () => void;
    onClearFilters: () => void;
}

export default function RawArticlesFilters({
    language,
    searchQuery,
    setSearchQuery,
    selectedSources,
    setSelectedSources,
    sourceMode,
    setSourceMode,
    onApplyFilters,
    onClearFilters,
}: RawArticlesFiltersProps) {
    const [availableSources, setAvailableSources] = useState<APISource[]>([]);
    const [loading, setLoading] = useState(false);
    const [expanded, setExpanded] = useState(false);
    const [hasActiveFilters, setHasActiveFilters] = useState(false);

    useEffect(() => {
        const loadSources = async () => {
            setLoading(true);
            try {
                const sources = await fetchSources();
                setAvailableSources(sources);
            } catch (error) {
                console.error('Failed to fetch sources:', error);
            } finally {
                setLoading(false);
            }
        };

        loadSources();
    }, []);

    useEffect(() => {
        setHasActiveFilters(searchQuery.trim() !== '' || selectedSources.length > 0);
    }, [searchQuery, selectedSources]);

    const handleSourceChange = (event: SelectChangeEvent<string[]>) => {
        const value = event.target.value;
        setSelectedSources(typeof value === 'string' ? value.split(',') : value);
    };

    const handleSourceModeChange = (event: SelectChangeEvent<Mode>) => {
        setSourceMode(event.target.value as Mode);
    };

    const getSourceModeLabel = (mode: Mode) => {
        switch (mode) {
            case 'contains_any':
                return language === 'ar' ? 'أي مصدر' : 'Any of these sources';
            case 'contains_all':
                return language === 'ar' ? 'جميع المصادر' : 'All of these sources';
            case 'contains_none':
                return language === 'ar' ? 'لا شيء' : 'None of these sources';
            default:
                return mode;
        }
    };

    const getSourceModeDescription = (mode: Mode) => {
        switch (mode) {
            case 'contains_any':
                return language === 'ar'
                    ? 'عرض المقالات من أي من المصادر المحددة'
                    : 'Show articles from any of the selected sources';
            case 'contains_all':
                return language === 'ar'
                    ? 'عرض المقالات من جميع المصادر المحددة (غير منطقي للمقالات الفردية)'
                    : 'Show articles from all selected sources (not logical for individual articles)';
            case 'contains_none':
                return language === 'ar'
                    ? 'عرض المقالات من المصادر غير المحددة'
                    : 'Show articles from sources not in the selection';
            default:
                return '';
        }
    };

    const handleClearFilters = () => {
        setSearchQuery('');
        setSelectedSources([]);
        setSourceMode('contains_any');
        onClearFilters();
    };

    return (
        <Paper
            elevation={1}
            sx={{
                border: '1px solid',
                borderColor: 'divider',
                borderRadius: 2,
                direction: language === 'ar' ? 'rtl' : 'ltr',
            }}
        >
            {/* Header */}
            <Box
                sx={{
                    p: 2,
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    cursor: 'pointer',
                    '&:hover': {
                        backgroundColor: 'action.hover',
                    },
                }}
                onClick={() => setExpanded(!expanded)}
            >
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
                    <FilterIcon color="primary" />
                    <Typography variant="h6" sx={{ fontWeight: 500 }}>
                        {language === 'ar' ? 'تصفية المقالات' : 'Filter Articles'}
                    </Typography>
                    {hasActiveFilters && (
                        <Typography variant="caption" color="primary" sx={{ fontWeight: 500 }}>
                            ({language === 'ar' ? 'نشط' : 'Active'})
                        </Typography>
                    )}
                </Box>

                <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                    {hasActiveFilters && (
                        <IconButton
                            size="small"
                            onClick={(e) => {
                                e.stopPropagation();
                                handleClearFilters();
                            }}
                            sx={{ color: 'error.main' }}
                        >
                            <ClearIcon fontSize="small" />
                        </IconButton>
                    )}
                    <IconButton
                        size="small"
                        sx={{
                            transform: expanded ? 'rotate(180deg)' : 'rotate(0deg)',
                            transition: 'transform 0.2s ease',
                        }}
                    >
                        <ExpandMoreIcon />
                    </IconButton>
                </Box>
            </Box>

            {/* Collapsible Content */}
            <Collapse in={expanded}>
                <Divider />
                <Box sx={{ p: 3 }}>
                    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 3 }}>
                        {/* Search Query */}
                        <Box>
                            <Typography variant="subtitle2" sx={{ mb: 1, fontWeight: 500 }}>
                                {language === 'ar' ? 'البحث في المقالات' : 'Search Articles'}
                            </Typography>
                            <TextField
                                fullWidth
                                placeholder={language === 'ar' ? 'ابحث في العنوان والمحتوى...' : 'Search in title and content...'}
                                value={searchQuery}
                                onChange={(e) => setSearchQuery(e.target.value)}
                                variant="outlined"
                                size="small"
                            />
                        </Box>

                        {/* Source Filter */}
                        <Box>
                            <Typography variant="subtitle2" sx={{ mb: 1, fontWeight: 500 }}>
                                {language === 'ar' ? 'المصادر' : 'Sources'}
                            </Typography>
                            <Box sx={{ display: 'flex', gap: 2, alignItems: 'flex-start' }}>
                                <FormControl sx={{ minWidth: 120 }} size="small">
                                    <Select
                                        value={sourceMode}
                                        onChange={handleSourceModeChange}
                                        input={<OutlinedInput />}
                                    >
                                        <MenuItem value="contains_any">
                                            {getSourceModeLabel('contains_any')}
                                        </MenuItem>
                                        <MenuItem value="contains_none">
                                            {getSourceModeLabel('contains_none')}
                                        </MenuItem>
                                    </Select>
                                </FormControl>

                                <FormControl sx={{ flex: 1 }} size="small">
                                    <Select
                                        multiple
                                        value={selectedSources}
                                        onChange={handleSourceChange}
                                        input={<OutlinedInput />}
                                        renderValue={(selected) => (
                                            <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 0.5 }}>
                                                {selected.map((value) => {
                                                    const source = availableSources.find(s => s.uuid === value);
                                                    return (
                                                        <Chip
                                                            key={value}
                                                            label={source?.name || value}
                                                            size="small"
                                                            color="primary"
                                                            variant="outlined"
                                                        />
                                                    );
                                                })}
                                            </Box>
                                        )}
                                        disabled={loading}
                                    >
                                        {availableSources.map((source) => (
                                            <MenuItem key={source.uuid} value={source.uuid}>
                                                {source.name}
                                            </MenuItem>
                                        ))}
                                    </Select>
                                </FormControl>
                            </Box>

                            {sourceMode && (
                                <Typography
                                    variant="caption"
                                    sx={{
                                        display: 'block',
                                        mt: 1,
                                        color: 'text.secondary',
                                        fontStyle: 'italic',
                                    }}
                                >
                                    {getSourceModeDescription(sourceMode)}
                                </Typography>
                            )}
                        </Box>

                        {/* Action Buttons */}
                        <Box sx={{ display: 'flex', gap: 2, justifyContent: 'flex-end', pt: 1 }}>
                            <Button
                                variant="outlined"
                                onClick={handleClearFilters}
                                size="medium"
                            >
                                {language === 'ar' ? 'مسح' : 'Clear'}
                            </Button>
                            <Button
                                variant="contained"
                                onClick={onApplyFilters}
                                size="medium"
                            >
                                {language === 'ar' ? 'تطبيق' : 'Apply'}
                            </Button>
                        </Box>
                    </Box>
                </Box>
            </Collapse>
        </Paper>
    );
} 