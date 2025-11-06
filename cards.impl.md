# Card Implementation Status

**Decklist:** blurple vs yellow-steel (42-main.log)

---

## Progress: 22/34 Cards Working (65%)

**Working cards:** 22
**Needs implementation:** 12

---

## Remaining Cards to Implement

| Card | What's Needed | Complexity |
|------|---------------|------------|
| **Sven - Reindeer Steed** | Ready target + restrict quest/challenge this turn | Medium - restriction flags |
| **Penny - Bolt's Person** | Heal 2 damage + grant Resist +1 until next turn | Medium - timing |
| **Belle - Accomplished Mystic** | Multi-target: move up to 3 damage from A to B | Medium - multi-target syntax |
| **Pete - Games Referee** | Block opponent actions until next turn | Medium - player-level restriction |
| **Pluto - Guard Dog** | Bodyguard keyword | Medium - challenge targeting |
| **Into the Unknown** | Song: ink exerted character | High - singing system |
| **The Troubadour** | Singer 4 keyword | High - singing system |
| **Elsa - Spirit of Winter** | Shift 6 keyword | High - shift system |
| **Rhino - Power Hamster** | Shift 2 keyword | High - shift system |
| **Monstro - Infamous Whale** | Activated ability: discard to ready | High - activated abilities |
| **Dumbo - Ninth Wonder** | Activated ability + ability granting | Very High - new systems |
| **Aurora - Holding Court** | Quest trigger + cost reduction | Very High - triggers + cost mods |
| **Daisy Duck - Donald's Date** | Quest trigger + deck reveal + opponent choice | Very High - multiple systems |
| **Tiana - Restaurant Owner** | Challenge trigger + opponent choice | Very High - challenge hooks |
| **Iago - Giant Spectral Parrot** | Vanish keyword | Low - but needs action targeting hook |
| **Vision of the Future** | Deck manipulation + ordering | Low - but needs UI |

---

## Implementation Priorities

### Phase 1: Medium Complexity (Good ROI)
These are tractable without new systems:

1. **Sven** - restriction flags (`cant_quest`, `cant_challenge`)
2. **Penny** - heal + temporary resist
3. **Belle** - multi-target damage transfer
4. **Pete** - player-level action restriction
5. **Pluto** - Bodyguard (challenge targeting filter)

**Estimated:** 2-3 sessions, gets you to 27/34 (79%)

---

### Phase 2: Major Systems (High Value)
These unlock multiple cards each:

#### Singing System
- **Into the Unknown** - Song effect already implemented
- **The Troubadour** - Singer modifier
- Unlocks singing for existing songs (Strength of a Raging Fire, Second Star)

**Estimated:** 1-2 sessions, enables 3+ cards

#### Shift System
- **Elsa - Spirit of Winter** - Shift 6 (DEEP FREEZE already works)
- **Rhino - Power Hamster** - Shift 2 (EPIC BALL already works)

**Estimated:** 1 session, enables 2 cards

**After Phase 2:** 32/34 cards (94%)

---

### Phase 3: Advanced Features (Defer)
Low ROI or very complex:

- **Activated abilities** (Dumbo, Monstro)
- **Quest triggers** (Aurora, Daisy)
- **Challenge triggers** (Tiana)
- **Opponent choices** (Daisy, Tiana)
- **Deck manipulation UI** (Vision, Daisy)
- **Vanish** (Iago)

---

## Quick Reference: What Already Works

**Keywords:** Rush ✅, Resist ✅, Challenger ✅, Evasive ✅, Support ✅
**Conditions:** WHILE_UNDAMAGED ✅, DURING_YOUR_TURN ✅, ALWAYS ✅
**Expirations:** END_OF_TURN ✅, END_OF_NEXT_TURN ✅, PERMANENT ✅

**Abilities:**
- Draw/discard effects ✅
- Damage dealing ✅
- Exerting ✅
- Banish/bounce ✅
- Ink manipulation ✅
- Free play ✅
- Temporary stat buffs ✅
- Conditional self-buffs ✅

**Cards fully working:**
- Basil, Doc, Genie, Hades, Lady, Madam Mim - Elephant, Mulan, Tipo
- Nala, Pluto (just needs Bodyguard), Rhino - One-Sixteenth Wolf, Rhino - Power Hamster (just needs Shift)
- Elsa - Fifth Spirit (just needs singing), Elsa - Spirit of Winter (just needs Shift)
- Monstro (just needs FULL BREACH)
- Fire the Cannons, Hypnotic Strength, Sail the Azurite Sea
- Tick-Tock

---

## Systems Needed Summary

| System | Cards Blocked | Priority |
|--------|---------------|----------|
| Singing | 3 cards | High |
| Shift | 2 cards | High |
| Activated abilities | 2 cards | Low |
| Quest triggers | 2 cards | Low |
| Challenge triggers | 1 card | Low |
| Opponent choices | 2 cards | Low |
| Bodyguard | 1 card | Medium |
| Multi-target | 1 card | Medium |
| Player restrictions | 1 card | Medium |
| Vanish | 1 card | Low |

---

**Recommendation:** Focus on Phase 1 (5 medium-complexity cards) to hit 79%, then tackle Singing + Shift to reach 94%.
