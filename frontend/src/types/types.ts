export interface User {
  id: string;
  email: string;
  preferences: {
    source_ids: string[];
    language: 'en' | 'ar';
  };
}

export interface NewsArticle {
  id: string;
  title: string;
  content: string;
  publish_date: string;
  language: 'en' | 'ar';
}

/** Used by both service and components */
export type Mode = 'contains_any' | 'contains_all' | 'contains_none';

/** Matches the fetchNews parameter shape */
export interface FetchNewsParams {
  sourceIds:    string[];
  sourceMode:   Mode;
  labelStrings: string[];
  labelMode:    Mode;
  startTime:    string;
  offset:       number;
  pageSize:     number;
  searchQuery: string; 
}


/** Sidebar “Source” shape from the API */
export interface APISource {
  uuid: string;
  name: string;
}

/** Props for FilterSidebar */
export interface FilterSidebarProps {
  draftSources:       string[];
  draftSourceMode:    Mode;
  draftTopics:        string[];
  draftTopicMode:     Mode;
  setDraftSources:    (ids: string[]) => void;
  setDraftSourceMode: (m: Mode)      => void;
  setDraftTopics:     (topics: string[]) => void;
  setDraftTopicMode:  (m: Mode)         => void;
  onClearAll:         () => void;
  onApply:            () => void;
}

/** Props for NewsStack */
export interface NewsStackProps {
  language: 'en' | 'ar';
  searchQuery?: string; 
}
