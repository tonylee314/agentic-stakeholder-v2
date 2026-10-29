import { useEffect, useState } from "react"

/** True while the page is in dark mode (the theme provider toggles a class on <html>). */
export function useIsDark() {
  const root = document.documentElement
  const [dark, setDark] = useState(() => root.classList.contains("dark"))
  useEffect(() => {
    const o = new MutationObserver(() => setDark(root.classList.contains("dark")))
    o.observe(root, { attributes: true, attributeFilter: ["class"] })
    return () => o.disconnect()
  }, [root])
  return dark
}
