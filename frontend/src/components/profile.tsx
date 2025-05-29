import { useEffect, useState } from 'react';
import axios from 'axios';
import { jwtDecode } from 'jwt-decode';
import {
  Box,
  Typography,
  Button,
  Select,
  MenuItem,
  InputLabel,
  FormControl,
  OutlinedInput,
  Chip,
  CircularProgress,
  Snackbar,
  Alert,
  IconButton,
} from '@mui/material';
import HomeIcon from '@mui/icons-material/Home';
import LogoutIcon from '@mui/icons-material/Logout';
import { useNavigate } from 'react-router-dom';

interface User {
  uuid: string;
  email: string;
  username: string;
  full_name: string;
  preferences: {
    source_ids: string[];
    language: 'en' | 'ar' | 'unknown';
  };
}

interface Source {
  uuid: string;
  name: string;
}

interface TokenPayload {
  sub: string;
}

export default function ProfilePage() {
  const [user, setUser] = useState<User | null>(null);
  const [sources, setSources] = useState<Source[]>([]);
  const [selectedSources, setSelectedSources] = useState<string[]>([]);
  const [language, setLanguage] = useState<string>('');
  const [loading, setLoading] = useState(true);
  const [success, setSuccess] = useState(false);
  const [error, setError] = useState('');
  const navigate = useNavigate();

  const isRTL = language === 'ar';

  const handleLogout = () => {
    localStorage.removeItem('authToken');
    navigate('/');
  };

 const handleBackHome = () => {
  window.location.href = '/';
};


  const handleUpdatePreferences = async () => {
    try {
      const token = localStorage.getItem('authToken');
      if (!token) throw new Error('No token');

      await axios.post(
        `${import.meta.env.VITE_API_URL}/api/users/update-preferences`,
        {
          language: language || 'unknown',
          source_ids: selectedSources,
        },
        {
          headers: { Authorization: `Bearer ${token}` },
        }
      );
      setSuccess(true);
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Failed to update preferences');
    }
  };

  useEffect(() => {
    async function fetchProfile() {
      try {
        const token = localStorage.getItem('authToken');
        if (!token) throw new Error('No token');

        const userRes = await axios.get(`${import.meta.env.VITE_API_URL}/api/users/me`, {
          headers: { Authorization: `Bearer ${token}` },
        });

        const sourcesRes = await axios.get(`${import.meta.env.VITE_API_URL}/api/news/sources`);

        const userData = userRes.data;

        setUser(userData);
        setSources(sourcesRes.data.sources || []);
        setSelectedSources(userData.preferences?.source_ids || []);
        setLanguage(userData.preferences?.language === 'unknown' ? '' : userData.preferences?.language);
      } catch (err: any) {
        console.error(err);
        localStorage.removeItem('authToken');
        navigate('/');
      } finally {
        setLoading(false);
      }
    }

    fetchProfile();
  }, [navigate]);

  if (loading) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100vh' }}>
        <CircularProgress />
      </Box>
    );
  }

  if (!user) {
    return (
      <Box sx={{ textAlign: 'center', mt: 8 }}>
        <Typography variant="h5">{isRTL ? 'المستخدم غير موجود' : 'User not found'}</Typography>
      </Box>
    );
  }

  return (
    <Box
      sx={{
        height: '100vh',
        width: '100vw',
        display: 'flex',
        justifyContent: 'center',
        alignItems: 'center',
        direction: isRTL ? 'rtl' : 'ltr',
      }}
    >
      <Box
        sx={{
          width: '70vw',
          maxWidth: 800,
          bgcolor: 'background.paper',
          boxShadow: 5,
          borderRadius: 3,
          p: 4,
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          gap: 2,
        }}
      >
        <Box sx={{ width: '100%', display: 'flex', justifyContent: 'space-between' }}>
          <IconButton onClick={handleBackHome} color="primary">
            <HomeIcon />
          </IconButton>
          <IconButton onClick={handleLogout} color="error">
            <LogoutIcon />
          </IconButton>
        </Box>

        <Typography variant="h4" sx={{ mb: 2 }}>
          {isRTL ? 'الملف الشخصي' : 'Profile'}
        </Typography>

        <Typography variant="h6">
          {isRTL ? `أهلاً ${user.full_name}` : `Welcome, ${user.full_name}`}
        </Typography>

        <Typography variant="subtitle1" sx={{ mb: 4 }}>
          {isRTL ? `البريد الإلكتروني: ${user.email}` : `Email: ${user.email}`}
        </Typography>

        <FormControl fullWidth sx={{ mb: 3 }}>
          <InputLabel>{isRTL ? 'اللغة' : 'Language'}</InputLabel>
          <Select
            value={language}
            onChange={(e) => setLanguage(e.target.value)}
            input={<OutlinedInput label={isRTL ? 'اللغة' : 'Language'} />}
          >
            <MenuItem value="en">English</MenuItem>
            <MenuItem value="ar">عربي</MenuItem>
          </Select>
        </FormControl>

        <FormControl fullWidth>
          <InputLabel>{isRTL ? 'المصادر' : 'Sources'}</InputLabel>
          <Select
            multiple
            value={selectedSources}
            onChange={(e) => setSelectedSources(e.target.value as string[])}
            input={<OutlinedInput label={isRTL ? 'المصادر' : 'Sources'} />}
            renderValue={(selected) => (
              <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 0.5 }}>
                {selected.map((id) => {
                  const source = sources.find((s) => s.uuid === id);
                  return <Chip key={id} label={source ? source.name : id} />;
                })}
              </Box>
            )}
          >
            {sources.map((source) => (
              <MenuItem key={source.uuid} value={source.uuid}>
                {source.name}
              </MenuItem>
            ))}
          </Select>
        </FormControl>

        <Button
          fullWidth
          variant="contained"
          sx={{ mt: 2 }}
          onClick={handleUpdatePreferences}
        >
          {isRTL ? 'حفظ التفضيلات' : 'Save Preferences'}
        </Button>
      </Box>

      <Snackbar
        open={success}
        autoHideDuration={4000}
        onClose={() => setSuccess(false)}
        anchorOrigin={{ vertical: 'top', horizontal: 'center' }}
      >
        <Alert severity="success" sx={{ width: '100%' }}>
          {isRTL ? 'تم تحديث التفضيلات بنجاح' : 'Preferences updated successfully!'}
        </Alert>
      </Snackbar>

      <Snackbar
        open={!!error}
        autoHideDuration={4000}
        onClose={() => setError('')}
        anchorOrigin={{ vertical: 'top', horizontal: 'center' }}
      >
        <Alert severity="error" sx={{ width: '100%' }}>
          {isRTL ? 'فشل التحديث' : error}
        </Alert>
      </Snackbar>
    </Box>
  );
}
