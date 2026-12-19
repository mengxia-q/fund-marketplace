import { Grid } from 'antd'

// Phones get the compact layout (bottom navigation, cards instead of wide tables).
export const useIsMobile = () => {
    const screens = Grid.useBreakpoint()
    return screens.md === false
}
