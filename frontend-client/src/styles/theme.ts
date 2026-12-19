import type { ThemeConfig } from 'antd'

// One palette for the customer site and the staff console: white surfaces, deep navy for
// brand and primary actions, a muted gold accent, green/red only for gains and losses.
export const palette = {
    navy: '#0b2545',
    navy2: '#13315c',
    blue: '#1d4ed8',
    gold: '#b08d57',
    bg: '#f4f6f9',
    surface: '#ffffff',
    border: '#e3e8ef',
    text: '#14202e',
    text2: '#556274',
    text3: '#8a95a5',
    up: '#0f8a5f',
    down: '#c2410c',
}

export const theme: ThemeConfig = {
    token: {
        colorPrimary: palette.navy,
        colorInfo: palette.blue,
        colorSuccess: palette.up,
        colorError: '#c62828',
        colorText: palette.text,
        colorTextSecondary: palette.text2,
        colorBorder: palette.border,
        colorBorderSecondary: '#edf0f4',
        colorBgLayout: palette.bg,
        borderRadius: 8,
        fontFamily: "'Inter Variable', Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif",
        fontSize: 14,
    },
    components: {
        Layout: { headerBg: palette.surface, bodyBg: palette.bg, headerHeight: 64, headerPadding: '0 24px' },
        Table: { headerBg: '#f7f9fb', headerColor: palette.text2, rowHoverBg: '#f5f8fc' },
        Card: { headerFontSize: 15 },
        Segmented: { itemSelectedBg: palette.surface },
        Menu: { horizontalItemSelectedColor: palette.navy, itemSelectedColor: palette.navy },
    },
}
