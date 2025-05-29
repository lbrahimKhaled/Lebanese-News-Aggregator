import { useEffect, useState, useRef } from 'react';
import FilterListIcon from '@mui/icons-material/FilterList';
import {
  Box,
  ToggleButton,
  ToggleButtonGroup,
  Autocomplete,
  TextField,
  Button,
  Typography
} from '@mui/material';
import './FilterSidebar.css';
import { fetchLabels } from '../services/newsService';
import { fetchPreferences, UserPreferences } from '../services/preferencesService';
import {
  APISource,
  FilterSidebarProps
} from '../types/types';

const DOMAIN = import.meta.env.VITE_API_URL;

export default function FilterSidebar({
  draftSources,
  draftSourceMode,
  draftTopics,
  draftTopicMode,
  setDraftSources,
  setDraftSourceMode,
  setDraftTopics,
  setDraftTopicMode,
  onClearAll,
  onApply,
}: FilterSidebarProps) {
  const [availableSources, setAvailableSources] = useState<APISource[]>([]);
  const [availableTopics, setAvailableTopics] = useState<string[]>([]);
  const [isOpen, setIsOpen] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);

  const [preferredSources, setPreferredSources] = useState<string[]>([]);
  const [loadingPreferences, setLoadingPreferences] = useState(true);

  // Fetch preferences with async inside useEffect
  useEffect(() => {
    async function loadPreferences() {
      setLoadingPreferences(true);
      const prefs: UserPreferences | null = await fetchPreferences();
      if (prefs && prefs.source_ids.length > 0) {
        setPreferredSources(prefs.source_ids);
      }
      setLoadingPreferences(false);
    }
    loadPreferences();
  }, []);

  // Sync preferredSources to draftSources if draftSources is empty
  useEffect(() => {
    if (!loadingPreferences && preferredSources.length > 0 && draftSources.length === 0) {
      setDraftSources(preferredSources);
    }
  }, [loadingPreferences, preferredSources, draftSources, setDraftSources]);

  // Fetch sources and labels on mount
  useEffect(() => {
    fetch(`${DOMAIN}/api/news/sources`)
      .then(r => r.json())
      .then(data => setAvailableSources(data.sources))
      .catch(console.error);

    fetchLabels()
      .then(setAvailableTopics)
      .catch(console.error);
  }, []);

  // Close sidebar when clicking outside
  useEffect(() => {
    const handler = (e: MouseEvent) => {
      if (
        isOpen &&
        containerRef.current &&
        !containerRef.current.contains(e.target as Node)
      ) {
        setIsOpen(false);
      }
    };
    document.addEventListener('mousedown', handler);
    return () => document.removeEventListener('mousedown', handler);
  }, [isOpen]);

  return (
    <aside
      ref={containerRef}
      className={`fs-sidebar ${isOpen ? 'open' : ''}`}
    >
      <div className="fs-handle" onClick={() => setIsOpen(o => !o)}>
        <FilterListIcon fontSize="small" />
      </div>
      <Box className="fs-content">
        {/* Sources Filter */}
        <Typography variant="subtitle2" gutterBottom>
          Source Filter
        </Typography>
        <ToggleButtonGroup
          value={draftSourceMode}
          exclusive
          size="small"
          onChange={(_, m) => m && setDraftSourceMode(m)}
          fullWidth
          className="fs-mode-group"
        >
          <ToggleButton value="contains_any">Any</ToggleButton>
          <ToggleButton value="contains_all">All</ToggleButton>
          <ToggleButton value="contains_none">None</ToggleButton>
        </ToggleButtonGroup>
        <Autocomplete
          multiple
          options={availableSources}
          getOptionLabel={o => o.name}
          value={availableSources.filter(s => draftSources.includes(s.uuid))}
          onChange={(_, v) => setDraftSources(v.map(x => x.uuid))}
          openOnFocus
          filterOptions={opts => opts}
          disableCloseOnSelect
          disablePortal
          slotProps={{ popper: { sx: { zIndex: 3000 } } }}
          renderInput={params => (
            <TextField {...params} label="Sources" size="small" />
          )}
          sx={{
            mb: 2,
            '& .MuiAutocomplete-inputRoot': { whiteSpace: 'normal' }
          }}
        />

        {/* Topics Filter */}
        <Typography variant="subtitle2" gutterBottom>
          Label Filter
        </Typography>
        <ToggleButtonGroup
          value={draftTopicMode}
          exclusive
          size="small"
          onChange={(_, m) => m && setDraftTopicMode(m)}
          fullWidth
          className="fs-mode-group"
        >
          <ToggleButton value="contains_any">Any</ToggleButton>
          <ToggleButton value="contains_all">All</ToggleButton>
          <ToggleButton value="contains_none">None</ToggleButton>
        </ToggleButtonGroup>
        <Autocomplete
          multiple
          options={availableTopics}
          value={draftTopics}
          onChange={(_, v) => setDraftTopics(v as string[])}
          openOnFocus
          filterOptions={opts => opts}
          disableCloseOnSelect
          disablePortal
          slotProps={{ popper: { sx: { zIndex: 3000 } } }}
          renderInput={params => (
            <TextField {...params} label="Topics" size="small" />
          )}
          sx={{
            mb: 2,
            '& .MuiAutocomplete-inputRoot': { whiteSpace: 'normal' }
          }}
        />

        {/* Actions */}
        <Box sx={{ display: 'flex', justifyContent: 'space-between', mt: 2 }}>
          <Button variant="outlined" size="small" onClick={onClearAll}>
            Clear
          </Button>
          <Button variant="contained" size="small" onClick={onApply}>
            Apply
          </Button>
        </Box>
      </Box>
    </aside>
  );
}
