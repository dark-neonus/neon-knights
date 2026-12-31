// Written by scripts/units.py from data/units/*.toml. Do not edit.
use super::*;

pub const KINDS: usize = 21;
/// Whose special behaviour each kind has: itself, or the unit it was copied from.
pub const LIKE: [u8; KINDS] = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20];
#[rustfmt::skip]
pub const DEFS: [UnitDef; KINDS] = [
    d(100.0, 0.15, 6.0, 25.0, 1.0, 2.0, false, 0.1, 1.0), // 0 U01 Swordsman
    d(110.0, 0.25, 5.1, 28.0, 1.3, 3.2, false, 0.25, 1.0), // 1 U02 Legionary
    d(70.0, 0.05, 6.0, 22.0, 1.8, 80.0, true, 0.0, 1.0), // 2 U03 Archer
    d(80.0, 0.1, 5.1, 45.0, 3.5, 110.0, true, 0.0, 1.0), // 3 U04 Crossbowman
    d(180.0, 0.4, 4.8, 40.0, 1.3, 2.2, false, 0.25, 1.2), // 4 U05 Knight
    d(260.0, 0.5, 4.2, 65.0, 1.8, 2.6, false, 0.1, 1.5), // 5 U06 Heavy Knight
    d(380.0, 0.6, 3.6, 90.0, 2.6, 2.8, false, 0.1, 2.5), // 6 U07 Paladin
    body(d(200.0, 0.25, 13.5, 35.0, 1.1, 2.5, false, 0.1, 1.0), 2.7, 0.6, 0.9), // 7 U08 Horseman
    d(45.0, 0.0, 5.8, 100.0, 2.3, 72.0, true, 0.0, 1.5), // 8 U09 Fire Mage
    d(45.0, 0.0, 5.8, 26.0, 3.4, 20.0, true, 0.0, 1.5), // 9 U10 Ice Mage
    body(d(15000.0, 0.3, 3.5, 110.0, 5.0, 4.0 * GREAT, false, 0.0, GREAT), 12.6 * GREAT, 2.8 * GREAT, 4.2 * GREAT), // 10 U11 War Elephant
    d(220.0, 0.3, 6.6, 50.0, 0.9, 2.5, false, 0.0, 1.5), // 11 U12 King
    d(200.0, 0.35, 6.3, 45.0, 1.0, 2.4, false, 0.2, 1.3), // 12 U13 Captain
    d(140.0, 0.15, 6.9, 35.0, 1.2, 2.4, false, 0.0, 1.2), // 13 U14 Angel Knight
    d(45.0, 0.0, 5.4, 6.0, 1.1, 1.5, false, 0.0, 1.0), // 14 U15 Peasant
    d(45.0, 0.0, 5.4, 6.0, 1.1, 1.5, false, 0.0, 1.0), // 15 U16 Peasant Woman
    body(d(200.0, 0.35, 9.0, 45.0, 1.0, 2.8, false, 0.1, 1.0), 2.7, 0.6, 0.9), // 16 U17 Captain on his horse
    d(135.0, 0.3, 4.2, 34.0, 1.9, 4.0, false, 0.25, 1.0), // 17 U17 Pikeman
    d(70.0, 0.05, 5.6, 14.0, 2.8, 26.0, true, 0.0, 1.0), // 18 U19 Priest
    body(d(35.0, 0.0, 8.1, 8.0, 0.7, 1.6, false, 0.0, 1.0), 1.3, 0.35, 0.0), // 19 U20 Believer
    body(d(35.0, 0.0, 8.1, 7.0, 2.6, 22.0, true, 0.0, 1.0), 1.3, 0.35, 0.0), // 20 U21 Stone Thrower
];
