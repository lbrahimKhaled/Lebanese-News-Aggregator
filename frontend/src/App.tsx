import { useState } from "react";
import { BrowserRouter as Router, Route, Routes } from "react-router-dom";
import { Box, Tabs, Tab } from "@mui/material";
import { GoogleOAuthProvider } from "@react-oauth/google";
import SearchAppBar from "./components/Appbar";
import NewsStack from "./components/NewsStack";
import AggregatedClaimsStack from "./components/AggregatedClaimsStack";
import AuthCallback from "./components/AuthCallback";
import ProfilePage from "./components/profile";

export default function App() {
  const [language, setLanguage] = useState<"en" | "ar">("ar");
  const [searchQuery, setSearchQuery] = useState("");
  const [activeTab, setActiveTab] = useState(0);

  const handleTabChange = (_: React.SyntheticEvent, newValue: number) => {
    setActiveTab(newValue);
  };

  return (
    <GoogleOAuthProvider clientId={import.meta.env.VITE_GOOGLE_CLIENT_ID}>
      <Router>
        <Box
          sx={{
            paddingTop: "64px",
            minHeight: "100vh",
            display: "flex",
            flexDirection: "column",
          }}
        >
          <SearchAppBar
            language={language}
            setLanguage={setLanguage}
            setSearchQuery={setSearchQuery}
          />
          <Box
            sx={{
              borderBottom: 1,
              borderColor: 'divider',
              backgroundColor: '#f8f9fa',
              boxShadow: '0 2px 4px rgba(0,0,0,0.05)',
              position: 'sticky',
              top: '64px',
              zIndex: 1000,
            }}
          >
            <Tabs
              value={activeTab}
              onChange={handleTabChange}
              centered
              sx={{
                direction: language === 'ar' ? 'rtl' : 'ltr',
                '& .MuiTabs-indicator': {
                  display: 'none'
                },
                '& .MuiTab-root': {
                  textTransform: 'none',
                  minWidth: 120,
                  fontSize: '1.1rem',
                  fontWeight: 500,
                  transition: 'all 0.3s ease',
                  '&:hover': {
                    backgroundColor: 'rgba(10, 25, 47, 0.04)',
                  },
                },
              }}
            >
              <Tab
                label={language === 'ar' ? 'ملخص' : 'Summary'}
                sx={{
                  color: '#0a192f',
                  '&.Mui-selected': {
                    color: '#0a192f',
                    fontWeight: 600,
                  },
                }}
              />
              <Tab
                label={language === 'ar' ? 'عاجل' : 'Urgent'}
                sx={{
                  color: '#0a192f',
                  '&.Mui-selected': {
                    color: '#0a192f',
                    fontWeight: 600,
                  },
                }}
              />
            </Tabs>
          </Box>
          <Routes>
            <Route
              path="/"
              element={
                <Box component="main" sx={{ p: 3 }}>
                  {activeTab === 0 ? (
                    <NewsStack language={language} searchQuery={searchQuery} />
                  ) : (
                    <AggregatedClaimsStack language={language} searchQuery={searchQuery} />
                  )}
                </Box>
              }
            />
            <Route path="/auth/callback" element={<AuthCallback />} />
            <Route path="/profile" element={<ProfilePage />} />
          </Routes>
        </Box>
      </Router>
    </GoogleOAuthProvider>
  );
}