/**
 * Utility functions for handling timezone-aware dates
 */

/**
 * Formats a date string or Date object to a user-friendly string with timezone information
 * @param date - Date string (ISO 8601) or Date object
 * @param language - Language for formatting ('en' or 'ar')
 * @returns Formatted date string
 */
export const formatDateWithTimezone = (date: Date | string | undefined, language: 'en' | 'ar' = 'en'): string => {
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

        return new Intl.DateTimeFormat(language === 'ar' ? 'ar-AE' : 'en-US', options).format(dateObj);
    } catch {
        return '';
    }
};

/**
 * Checks if a date string includes timezone information
 * @param dateString - ISO 8601 date string
 * @returns True if the date string includes timezone info
 */
export const hasTimezoneInfo = (dateString: string): boolean => {
    return dateString.includes('+') || dateString.includes('Z') || dateString.includes('-');
};

/**
 * Converts a date to the user's local timezone and returns it as a Date object
 * @param date - Date string (ISO 8601) or Date object
 * @returns Date object in local timezone
 */
export const toLocalDate = (date: Date | string): Date => {
    if (typeof date === 'string') {
        return new Date(date);
    }
    return date;
};

/**
 * Gets the timezone offset string for display purposes
 * @param date - Date object
 * @returns Timezone offset string (e.g., "+05:00", "-08:00")
 */
export const getTimezoneOffset = (date: Date): string => {
    const offset = date.getTimezoneOffset();
    const hours = Math.abs(Math.floor(offset / 60));
    const minutes = Math.abs(offset % 60);
    const sign = offset <= 0 ? '+' : '-';
    return `${sign}${hours.toString().padStart(2, '0')}:${minutes.toString().padStart(2, '0')}`;
}; 