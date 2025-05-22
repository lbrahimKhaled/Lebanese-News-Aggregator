import * as React from "react";
import { styled, alpha } from "@mui/material/styles";
import AppBar from "@mui/material/AppBar";
import Box from "@mui/material/Box";
import Toolbar from "@mui/material/Toolbar";
import IconButton from "@mui/material/IconButton";
import Typography from "@mui/material/Typography";
import InputBase from "@mui/material/InputBase";
import SearchIcon from "@mui/icons-material/Search";
import LanguageIcon from "@mui/icons-material/Language";
import Menu from "@mui/material/Menu";
import MenuItem from "@mui/material/MenuItem";
import Snackbar from "@mui/material/Snackbar";
import Alert from "@mui/material/Alert";
import Avatar from "@mui/material/Avatar";
import PersonOutlineIcon from "@mui/icons-material/PersonOutline";
import { useGoogleLogin } from "@react-oauth/google";
import { useNavigate } from "react-router-dom";
import Tooltip from "@mui/material/Tooltip";

const Search = styled("div")(({ theme }) => ({
  position: "relative",
  borderRadius: theme.shape.borderRadius,
  // backgroundColor: alpha(theme.palette.common.black, 0.05),
  backgroundColor: "#f0f4ff",
  "&:hover": {
    // backgroundColor: alpha(theme.palette.common.black, 0.08),
    backgroundColor: "#dbe8ff",
  },
  width: "100%",
  [theme.breakpoints.up("sm")]: {
    width: "auto",
  },
}));

const SearchIconWrapper = styled("div")(({ theme }) => ({
  padding: theme.spacing(0, 2),
  height: "100%",
  position: "absolute",
  pointerEvents: "none",
  display: "flex",
  alignItems: "center",
  justifyContent: "center",
}));

const StyledInputBase = styled(InputBase)(({ theme }) => ({
  color: "#0a192f",
  width: "100%",
  "& .MuiInputBase-input": {
    padding: theme.spacing(1, 1, 1, 0),
    transition: theme.transitions.create("width"),
  },
}));

interface SearchAppBarProps {
  language: "en" | "ar";
  setLanguage: React.Dispatch<React.SetStateAction<"en" | "ar">>;
  setSearchQuery: React.Dispatch<React.SetStateAction<string>>; // New UI BAHAA
}

export default function SearchAppBar({
  language,
  setLanguage,
  setSearchQuery,
}: SearchAppBarProps) {
  // New UI BAHAA
  const [anchorEl, setAnchorEl] = React.useState<null | HTMLElement>(null);
  const [errorMessage, setErrorMessage] = React.useState("");
  const [openError, setOpenError] = React.useState(false);
  const isRTL = language === "ar";
  const navigate = useNavigate();
  const isLoggedIn = Boolean(localStorage.getItem("authToken"));

  const handleCloseError = () => setOpenError(false);

  const handleGoogleLogin = useGoogleLogin({
    flow: "auth-code",
    onSuccess: async (codeResponse) => {
      try {
        const response = await fetch(
          `${import.meta.env.VITE_API_URL}/api/auth/google/callback`,
          {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ code: codeResponse.code }),
          }
        );

        const responseText = await response.text();

        if (!response.ok) {
          throw new Error(responseText || "Authentication failed");
        }

        let data;
        try {
          data = JSON.parse(responseText);
        } catch (err) {
          console.error("Failed to parse response as JSON:", err);
          throw new Error("Invalid server response format");
        }

        localStorage.setItem("authToken", data.access_token);
        navigate("/");
      } catch (error) {
        const message = error instanceof Error ? error.message : "Login failed";
        console.error("Login error:", message);
        setErrorMessage(message);
        setOpenError(true);
      }
    },
    onError: (error) => {
      const message = error.error_description || "Google login failed";
      console.error("Google auth error:", message);
      setErrorMessage(message);
      setOpenError(true);
    },
  });

  const handleAccountAction = () => {
    if (isLoggedIn) {
      navigate("/profile");
    } else {
      handleGoogleLogin();
    }
  };

  const handleRefresh = () => {
    navigate("/");
  };

  return (
    <>
      <AppBar
        position="fixed"
        sx={{
          width: "100%",
          backgroundColor: "#ffffff",
          direction: isRTL ? "rtl" : "ltr",
        }}
      >
        <Toolbar sx={{ justifyContent: "space-between" }}>
          <Box sx={{ display: "flex", alignItems: "center", gap: 0.75 }}>
            <Tooltip
              title={
                isLoggedIn
                  ? isRTL
                    ? "الملف الشخصي"
                    : "Profile"
                  : isRTL
                  ? "تسجيل الدخول"
                  : "Login"
              }
            >
              <Avatar
                onClick={handleAccountAction}
                sx={{
                  width: 36,
                  height: 36,
                  bgcolor: isLoggedIn ? "transparent" : "#f5f5f5",
                  backgroundImage: isLoggedIn
                    ? "linear-gradient(45deg,rgb(124, 188, 241) 100%,rgb(8, 57, 120) 50%,rgb(209, 190, 246) 100%)"
                    : "none",
                  border: isLoggedIn ? "none" : "1px solid #e0e0e0",
                  transition:
                    "transform 0.2s ease-in-out, background-color 0.2s ease-in-out",
                  "&:hover": {
                    transform: "scale(1.1)",
                    bgcolor: isLoggedIn ? "transparent" : "#e8e8e8",
                  },
                  cursor: "pointer",
                  "& .MuiSvgIcon-root": {
                    color: isLoggedIn ? "white" : "#757575",
                    fontSize: "1.25rem",
                  },
                }}
              >
                <PersonOutlineIcon />
              </Avatar>
            </Tooltip>

            <IconButton
              edge="start"
              color="inherit"
              aria-label="language"
              onClick={(e) => setAnchorEl(e.currentTarget)}
              sx={{ color: "black" }}
            >
              <LanguageIcon />
            </IconButton>

            <Menu
              anchorEl={anchorEl}
              open={Boolean(anchorEl)}
              onClose={() => setAnchorEl(null)}
            >
              <MenuItem onClick={() => setLanguage("en")}>English</MenuItem>
              <MenuItem onClick={() => setLanguage("ar")}>عربي</MenuItem>
            </Menu>
          </Box>

          <Typography
            variant="h6"
            component="div"
            onClick={handleRefresh}
            sx={{
              position: "absolute",
              left: "50%",
              transform: "translateX(-50%)",
              color: "black",
              cursor: "pointer",
              "&:hover": {
                textDecoration: "underline",
              },
            }}
          >
            {isRTL ? "الأخبار" : "NEWS"}
          </Typography>

          <Search
            sx={{
              width: isRTL ? 100 : 100,
              marginLeft: isRTL ? 1 : 0,
              marginRight: isRTL ? 0 : 1,
            }}
          >
            <SearchIconWrapper
              sx={{
                [isRTL ? "right" : "left"]: 0,
              }}
            >
              <SearchIcon sx={{ color: "text.secondary" }} />
            </SearchIconWrapper>
            <StyledInputBase
              placeholder={isRTL ? "بحث..." : "Search..."}
              inputProps={{ "aria-label": "search" }}
              onChange={(e) => setSearchQuery(e.target.value)} // New UI BAHAA
              sx={{
                "& .MuiInputBase-input": {
                  [isRTL
                    ? "paddingRight"
                    : "paddingLeft"]: `calc(1em + ${48}px)`,
                },
              }}
            />
          </Search>
        </Toolbar>
      </AppBar>

      <Snackbar
        open={openError}
        autoHideDuration={6000}
        onClose={handleCloseError}
        anchorOrigin={{ vertical: "top", horizontal: "center" }}
      >
        <Alert
          onClose={handleCloseError}
          severity="error"
          sx={{ width: "100%" }}
        >
          {errorMessage}
        </Alert>
      </Snackbar>
    </>
  );
}
