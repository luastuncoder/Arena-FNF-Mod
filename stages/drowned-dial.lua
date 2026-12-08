-- The Drowned Dial: procedural blockout for Psych Engine 0.6.3.
-- Replace these colored rectangles with finished sprites when the art is ready.

local activeMood = "tidebound"
local baseRadioGlow = 0.35

local function makeBlock(tag, x, y, width, height, color, scrollX, scrollY, front)
    makeLuaSprite(tag, nil, x, y)
    makeGraphic(tag, width, height, color)
    setScrollFactor(tag, scrollX or 1, scrollY or 1)
    addLuaSprite(tag, front == true)
end

local function applySongMood()
    local track = string.lower(songName or "")
    activeMood = "tidebound"
    local beacon = 0.16
    baseRadioGlow = 0.35
    local static = 0.015
    local dawn = 0

    if string.find(track, "static bloom", 1, true) then
        activeMood = "static bloom"
        beacon = 0.045
        baseRadioGlow = 0.78
        static = 0.22
    elseif string.find(track, "last transmission", 1, true) then
        activeMood = "last transmission"
        beacon = 0.32
        baseRadioGlow = 0.5
        static = 0
        dawn = 0.12
    end

    setProperty("beaconBeam.alpha", beacon)
    setProperty("radioGlow.alpha", baseRadioGlow)
    setProperty("staticWash.alpha", static)
    setProperty("dawnWash.alpha", dawn)
end

function onCreate()
    -- Distant night, moon and sea.
    makeBlock("nightSky", -1200, -600, 4200, 1800, "111A35", 0.12, 0.12, false)
    makeBlock("moon", 940, -60, 150, 150, "D9D5C4", 0.2, 0.2, false)
    makeBlock("sea", -1200, 330, 4200, 900, "173B4A", 0.35, 0.35, false)
    makeBlock("waterline", -1000, 330, 4000, 5, "77B9B0", 0.35, 0.35, false)
    makeBlock("waterGlintA", 220, 405, 250, 4, "91C8BE", 0.4, 0.4, false)
    makeBlock("waterGlintB", 730, 475, 180, 3, "6FAFA8", 0.4, 0.4, false)

    -- Lighthouse silhouette, lantern cap, slanted beam and attached radio booth.
    makeBlock("lightHouseTower", -310, 80, 205, 510, "30334A", 0.7, 0.7, false)
    makeBlock("towerCap", -330, 50, 245, 48, "68604E", 0.7, 0.7, false)
    makeBlock("lanternRoom", -300, 4, 185, 52, "D1A75E", 0.7, 0.7, false)
    makeBlock("lanternWindow", -284, 14, 153, 30, "F7D27E", 0.7, 0.7, false)
    makeBlock("beaconBeam", -205, 20, 1800, 112, "F4D99A", 0.22, 0.22, false)
    setProperty("beaconBeam.angle", -8)

    makeBlock("radioBooth", 720, 195, 360, 355, "252B42", 0.7, 0.7, false)
    makeBlock("boothRoof", 690, 170, 420, 38, "6E624D", 0.7, 0.7, false)
    makeBlock("dialWindow", 820, 250, 150, 150, "426A70", 0.7, 0.7, false)
    makeBlock("dialFace", 858, 288, 74, 74, "C6AD75", 0.7, 0.7, false)
    makeBlock("radioGlow", 1000, 222, 38, 24, "F4B84F", 0.7, 0.7, false)
    makeBlock("aerial", 1032, 105, 5, 70, "A6A39A", 0.7, 0.7, false)
    makeBlock("boothDoor", 748, 408, 70, 142, "171D32", 0.7, 0.7, false)

    -- Boardwalk planks, rope rail, posts and front lip.
    makeBlock("boardwalkDeck", -1200, 570, 4200, 210, "493F3C", 1, 1, false)
    makeBlock("deckEdge", -1200, 570, 4200, 22, "85705A", 1, 1, false)
    for plank = 0, 13 do
        makeBlock("plankLine" .. plank, -1180 + plank * 310, 612, 4, 162, "342F36", 1, 1, false)
    end
    makeBlock("railPostLeft", -160, 485, 18, 100, "665642", 1, 1, false)
    makeBlock("railPostRight", 1180, 485, 18, 100, "665642", 1, 1, false)
    makeBlock("ropeRail", -160, 500, 1360, 10, "B19B70", 1, 1, false)
    makeBlock("foregroundLip", -1200, 740, 4200, 110, "292B3A", 1, 1, true)

    -- Atmospheric tints are intentionally behind the character sprites.
    makeBlock("staticWash", -1200, -600, 4200, 1800, "91B4C6", 0, 0, false)
    makeBlock("dawnWash", -1200, -600, 4200, 1800, "E6A66B", 0, 0, false)

    applySongMood()
end

function onBeatHit()
    if activeMood == "static bloom" then
        if curBeat % 2 == 0 then
            setProperty("radioGlow.alpha", baseRadioGlow)
        else
            setProperty("radioGlow.alpha", 0.42)
        end
    end
end
