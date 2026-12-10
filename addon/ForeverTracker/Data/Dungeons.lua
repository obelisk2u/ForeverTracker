-- The boss whose kill finishes each dungeon, by instance map ID: a copy of
-- backend/app/reconciliation/final_encounters.json, kept in sync by addon/tests/test_addon.py.
-- Groups formed outside the dungeon finder never get a completion event, so the records window
-- counts a run that kills one of these bosses as completed, as the website does (FT.clearedBy).
local _, FT = ...

FT.FINAL_ENCOUNTERS = {
  [33] = { [2755] = true }, -- Shadowfang Keep: Archmage Arugal
  [34] = { [2760] = true }, -- Stormwind Stockade: Bazil Thredd
  [36] = { [2747] = true }, -- Deadmines: Edwin VanCleef
  [43] = { [592] = true }, -- Wailing Caverns: Mutanus the Devourer
  [47] = { [2778] = true }, -- Razorfen Kraul: Charlga Razorflank
  [48] = { [2910] = true, [2767] = true, [2891] = true }, -- Blackfathom Deeps: Aku'mai
  [70] = { [554] = true }, -- Uldaman: Archaedas
  [90] = { [2772] = true, [2940] = true }, -- Gnomeregan: Mekgineer Thermaplugg
  [129] = { [2785] = true }, -- Razorfen Downs: Amnennar the Coldbringer
  [189] = { [2779] = true, [447] = true, [448] = true, [450] = true }, -- Scarlet Monastery: Bloodmage Thalnos, Arcanist Doan, Herod, High Inquisitor Whitemane
  [209] = { [600] = true }, -- Zul'Farrak: Chief Ukorz Sandscalp
  [229] = { [275] = true, [3069] = true }, -- Blackrock Spire: Overlord Wyrmthalak, General Drakkisath
  [230] = { [2790] = true }, -- Blackrock Depths: Emperor Dagran Thaurissan
  [289] = { [2801] = true }, -- Scholomance: Darkmaster Gandling
  [329] = { [478] = true, [484] = true }, -- Stratholme: Balnazzar, Baron Rivendare
  [349] = { [429] = true }, -- Maraudon: Princess Theradras
  [389] = { [2735] = true }, -- Ragefire Chasm: Bazzalan
  [429] = { [346] = true, [361] = true, [368] = true }, -- Dire Maul: Alzzin the Wildshaper, Prince Tortheldrin, King Gordok
  [2784] = { [3080] = true }, -- Demon Fall Canyon: Azgaloth
  [2959] = { [3303] = true }, -- City of Dalaran: Shade of the Archmage
  [2970] = { [3479] = true }, -- The Drowned City: Min'loth the Serpent
  [2998] = { [3482] = true }, -- Excavation Site: Wetlands: Relic Guardian
  [3039] = { [3451] = true }, -- Krol'dok Stronghold: Overseer Mugg
  [3065] = { [3496] = true }, -- The Hall of Thanes: Durgen Dirgehammer
}

-- Dungeons whose final boss is not known (the client's encounter order and real clears disagree, or
-- nobody has cleared one yet), by map ID: every boss the game lists for them. A run that kills all
-- of them is completed, whichever died last. A copy of the "bosses" in
-- backend/app/reconciliation/final_encounters.json, kept in sync by the same test.
FT.EVERY_BOSS = {
  [109] = { [3582] = true, [3583] = true, [3584] = true, [3585] = true, [3586] = true, [3587] = true, [3588] = true, [3589] = true }, -- Sunken Temple: Atal'alarion, Avatar of Hakkar, Shade of Eranikus, Hazzas, Morphaz, Weaver, Dreamscythe, Jammal'an the Prophet
  [2875] = { [3141] = true, [3146] = true, [3144] = true, [3145] = true, [3143] = true, [3152] = true, [3168] = true, [3169] = true, [3170] = true, [3171] = true, [3172] = true }, -- Karazhan Crypts: Harbinger of Sin, Creeping Malison, Three Little Wolves, Dark Rider, Kharon, Unk'omon, Hans and Greta, The Ugly Goblin, Kaigy Maryla, Sairuh Maryla, Barian Maryla
  [2974] = { [3315] = true, [3316] = true, [3327] = true, [3322] = true, [3334] = true, [3323] = true, [3336] = true }, -- Blackmaw Hold: Withermaw, Impaan the Imprisoner, Elder Shaman Bloodmane, Bonesnout the Unbroken, Varrox Bleakhoof, Blackmaw Behemoth, Unbound Spirit
  [2994] = { [3403] = true, [3410] = true, [3418] = true, [3415] = true, [3409] = true }, -- Alcaz Prison: Overseer Wrex, Tidemistress Ca'zass, Katerina the Cleaner, The Questioner, Blazeroar
  [2999] = { [3353] = true, [3357] = true, [3355] = true, [3408] = true, [3411] = true, [3412] = true, [3354] = true }, -- Ruins of Lordaeron: Witherfang, The Abandoned, The Butcher, Lordaeron Captain, Viktor the Vile, Bjork, Rath'mael
  [3001] = { [3498] = true, [3499] = true, [3500] = true, [3501] = true, [3507] = true, [3503] = true, [3504] = true, [3597] = true, [3505] = true, [3600] = true, [3502] = true }, -- The Shaper's Terrace: Titanosaur, Ravasaur Hunters, Thunderhoof, Venomridge, Direhorn Matriarch, Cinder, King Op, Snowtalon, Bolt, Vitrix, Nanaya
}

-- How a run with no completion event shows it finished its dungeon: "final" when it killed the
-- final boss, "every" when it killed every boss of a dungeon in FT.EVERY_BOSS, otherwise nil.
-- killed: encounter ID -> true for each boss the run killed.
function FT.clearedBy(mapId, killed)
  for id in pairs((mapId and FT.FINAL_ENCOUNTERS[mapId]) or {}) do
    if killed[id] then
      return "final"
    end
  end
  local every = mapId and FT.EVERY_BOSS[mapId]
  if not every then
    return nil
  end
  for id in pairs(every) do
    if not killed[id] then
      return nil
    end
  end
  return "every"
end

-- Dungeons whose wings share one instance map ID, by map ID: each wing's bosses. A run is in the
-- wing of the first of these bosses it pulls; one that pulls none is the whole dungeon. A copy of
-- the "wings" in backend/app/reconciliation/final_encounters.json, kept in sync by the same test.
FT.WINGS = {
  [189] = { -- Scarlet Monastery
    { key = "graveyard", name = "Graveyard", bosses = { [444] = true, [2779] = true } }, -- Interrogator Vishas, Bloodmage Thalnos
    { key = "library", name = "Library", bosses = { [446] = true, [447] = true } }, -- Houndmaster Loksey, Arcanist Doan
    { key = "armory", name = "Armory", bosses = { [448] = true } }, -- Herod
    { key = "cathedral", name = "Cathedral", bosses = { [449] = true, [450] = true } }, -- High Inquisitor Fairbanks, High Inquisitor Whitemane
  },
}

-- The wing a boss belongs to, or nil.
function FT.wingOfBoss(mapId, encounterId)
  for _, wing in ipairs((mapId and FT.WINGS[mapId]) or {}) do
    if wing.bosses[encounterId] then
      return wing
    end
  end
  return nil
end

-- The wing a run is in (that of the first wing boss it pulled), or nil.
function FT.wingOf(run)
  local mapId = type(run) == "table" and type(run.instance) == "table" and run.instance.map_id
  if not (mapId and FT.WINGS[mapId]) then
    return nil
  end
  for _, e in ipairs(run.encounters or {}) do
    local wing = FT.wingOfBoss(mapId, e.encounter_id)
    if wing then
      return wing
    end
  end
  return nil
end

-- The run's dungeon as players name it: "Scarlet Monastery: Library" once a Library boss is pulled.
function FT.dungeonName(run)
  local name = type(run) == "table" and type(run.instance) == "table" and run.instance.name or nil
  local wing = FT.wingOf(run)
  if name and wing then
    return name .. ": " .. wing.name
  end
  return name
end
