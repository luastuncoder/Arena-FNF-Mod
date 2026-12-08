-- The Drowned Dial: aligned image layers imported from the supplied panorama.
-- Re-import sources with scripts/generate_moonwake_art.py.

local activeMood = "tidebound"
local baseLightingAlpha = 0.78

local function addLayer(tag, image, x, y, scroll)
    makeLuaSprite(tag, image, x, y)
    setScrollFactor(tag, scroll, scroll)
    addLuaSprite(tag, false)
end

local function applySongMood()
    local track = string.lower(songName or "")
    activeMood = "tidebound"
    baseLightingAlpha = 0.78

    if string.find(track, "static bloom", 1, true) then
        activeMood = "static bloom"
        baseLightingAlpha = 0.3
    elseif string.find(track, "last transmission", 1, true) then
        activeMood = "last transmission"
        baseLightingAlpha = 1
    end

    setProperty("lightingFx.alpha", baseLightingAlpha)
end

function onCreate()
    -- All five generated layers share the same origin and parallax for pixel alignment.
    addLayer("sky", "stages/drowned-dial/sky", -320, -40, 0.7)
    addLayer("sea", "stages/drowned-dial/sea", -320, -40, 0.7)
    addLayer("structures", "stages/drowned-dial/structures", -320, -40, 0.7)
    addLayer("lightingFx", "stages/drowned-dial/lighting-fx", -320, -40, 0.7)
    addLayer("boardwalk", "stages/drowned-dial/boardwalk", -320, -40, 0.7)
    applySongMood()
end

function onBeatHit()
    if activeMood == "static bloom" then
        if curBeat % 2 == 0 then
            setProperty("lightingFx.alpha", baseLightingAlpha)
        else
            setProperty("lightingFx.alpha", 0.78)
        end
    end
end
