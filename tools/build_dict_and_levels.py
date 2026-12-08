#!/usr/bin/env python3
"""
Builds the offline English dictionary, definitions index, and 5,100 validated
crossword levels for Word Connect X.

Output assets (written to app/src/main/assets/):
  - dictionary.wcx   (gzipped TSV: WORD\tTIER)
  - definitions.wcx  (chunked A-Z gzipped TSV blocks with offset table)
  - levels.wcx       (chunked 100-level gzipped blocks with random-access table)
"""
import gzip
import json
import os
import random
import re
import struct
import time
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(ROOT, "tools", "raw_dict")
ASSETS_DIR = os.path.join(ROOT, "app", "src", "main", "assets")
os.makedirs(ASSETS_DIR, exist_ok=True)

# Comprehensive blocklist of offensive, profane, vulgar, slur, or inappropriate words
BLOCKED_WORDS = {
    "ANAL", "ANUS", "ARSE", "ARSED", "ARSES", "ASS", "ASSES", "BASTARD", "BASTARDS",
    "BITCH", "BITCHES", "BITCHY", "BLOWJOB", "BOLLOCK", "BOLLOCKS", "BONER", "BONERS",
    "BOOB", "BOOBS", "BUGGER", "BULLSHIT", "BUTT", "CHINK", "CLIT", "COCK", "COCKS",
    "COON", "COONS", "CRAP", "CRAPS", "CRAPPY", "CUM", "CUMS", "CUNT", "CUNTS",
    "DAMN", "DAMNED", "DICK", "DICKS", "DILDO", "DILDOS", "DOUCHE", "DYKE", "DYKES",
    "ERECTION", "FAG", "FAGGOT", "FAGS", "FART", "FARTS", "FECES", "FELCH", "FUCK",
    "FUCKED", "FUCKER", "FUCKS", "GENITAL", "GENITALS", "GOOK", "GROPE", "HELL",
    "HEROIN", "HOE", "HOES", "HOMO", "HORNY", "INCEST", "JACKASS", "JERKOFF", "JIZZ",
    "KIKE", "KIKES", "KINK", "KINKY", "LABIA", "LESBIAN", "LUST", "METH", "MILF",
    "MORON", "NAZI", "NAZIS", "NEGRO", "NIGGA", "NIGGER", "NIGGERS", "NIPPLE",
    "NIPPLES", "NUDE", "NUDES", "ORGASM", "ORGY", "PANTY", "PANTIES", "PEDO",
    "PENIS", "PENISES", "PERV", "PERVERT", "PIMP", "PIMPS", "PISS", "PISSED",
    "POOP", "PORN", "PORNO", "PRICK", "PRICKS", "PROSTITUTE", "PUBIC", "PUSSY",
    "QUEEF", "QUEER", "RAPE", "RAPED", "RAPES", "RAPIST", "RECTUM", "RETARD",
    "RIMJOB", "SCROTUM", "SEMEN", "SEX", "SEXES", "SEXY", "SHAG", "SHIT", "SHITS",
    "SHITTY", "SKANK", "SLUT", "SLUTS", "SLUTTY", "SMUT", "SNATCH", "SODOMY",
    "SPERM", "SPIC", "SPICK", "SUCK", "SUICIDE", "SYPHILIS", "TAMPON", "TESTICLE",
    "TIT", "TITS", "TITTY", "TURD", "TURDS", "TWAT", "TWATS", "URINE", "VAGINA",
    "VAGINAS", "VIAGRA", "VULVA", "WANK", "WANKER", "WEED", "WHORE", "WHORES",
    "WTF", "XXX", "COCAINE", "CRACKHEAD", "CRAPPER", "FETISH", "BONK", "JAP",
    "CHOLO", "SPUNK", "BONG", "DOPE", "STALKER", "ABORT", "ABORTION", "MURDER",
    "SLAUGHTER", "TORTURE", "TERROR", "TERRORIST", "BOMB", "BOMBS", "CORPSE",
    "INCEL", "CUCK", "THOT", "SIMP", "BUTTHOLE", "ASSHOLE", "SHITHEAD",
}

BLOCKED_SUBSTRINGS = (
    "FUCK", "SHIT", "CUNT", "NIGG", "FAGG", "DICK", "COCK", "PUSS", "WHOR",
    "SLUT", "BITCH", "PORN", "PENIS", "VAGIN", "ANUS", "ANAL", "RAPE", "NAZI",
)

# Awkward/obscure short words to exclude from primary crossword target sets
AWKWARD_TARGETS = {
    "AAR", "AAS", "ABA", "ABB", "ABO", "ABS", "ABY", "ADO", "ADS", "ADZ",
    "AFF", "AFT", "AGA", "AHA", "AHI", "AHS", "AIA", "AIN", "AIS", "AIT",
    "ALA", "ALB", "ALE", "ALL", "ALP", "ALS", "ALT", "AMA", "AMI", "AMP",
    "AMU", "ANA", "ANE", "ANI", "ANS", "ANY", "APE", "APO", "APP", "ARB",
    "ARF", "ARK", "ARS", "ASH", "ASK", "ASP", "ATE", "ATT", "AUK", "AVA",
    "AVE", "AVO", "AWA", "AWE", "AWL", "AWN", "AXE", "AYE", "AYS", "AZO",
    "BAA", "BAL", "BAP", "BAS", "BAY", "BEL", "BEN", "BES", "BET", "BEY",
    "BIB", "BID", "BIO", "BIS", "BOA", "BOB", "BOD", "BOG", "BOO", "BOP",
    "BOS", "BOT", "BRA", "BRO", "BRR", "BUB", "BUD", "BUG", "BUM", "BUN",
    "BUR", "BUS", "BYE", "BYS", "CAB", "CAD", "CAM", "CAP", "CAW", "CAY",
    "CEE", "CEL", "CEP", "CHI", "CIG", "CIS", "COB", "COD", "COG", "COL",
    "CON", "COO", "COP", "COR", "COS", "COT", "COX", "COY", "COZ", "CRU",
    "CUB", "CUD", "CUE", "CUR", "CUT", "CWM", "DAB", "DAD", "DAG", "DAH",
    "DAK", "DAL", "DAN", "DAP", "DAW", "DEB", "DEE", "DEF", "DEL", "DEV",
    "DEW", "DEX", "DEY", "DIB", "DID", "DIE", "DIF", "DIM", "DIN", "DIP",
    "DIS", "DIT", "DOC", "DOE", "DOL", "DOM", "DON", "DOR", "DOS", "DOT",
    "DOW", "DRY", "DUB", "DUD", "DUE", "DUG", "DUH", "DUI", "DUN", "DUO",
    "DUP", "DYE", "EAR", "EAU", "EBB", "ECU", "EDH", "EDS", "EEK", "EEL",
    "EFF", "EFS", "EFT", "EGG", "EGO", "EKE", "ELD", "ELF", "ELK", "ELL",
    "ELM", "ELS", "EME", "EMS", "EMU", "ENG", "ENS", "EON", "ERA", "ERE",
    "ERG", "ERN", "ERR", "ERS", "ESS", "ETA", "ETH", "EVE", "EWE", "EYE",
    "FAB", "FAD", "FAN", "FAR", "FAS", "FAT", "FAX", "FAY", "FED", "FEE",
    "FEH", "FEM", "FEN", "FER", "FES", "FET", "FEU", "FEW", "FEY", "FEZ",
    "FIB", "FID", "FIE", "FIG", "FIL", "FIN", "FIR", "FIT", "FIX", "FIZ",
    "FLU", "FLY", "FOB", "FOE", "FOG", "FOH", "FON", "FOP", "FOR", "FOU",
    "FOX", "FOY", "FRO", "FRY", "FUB", "FUD", "FUG", "FUN", "FUR", "GAB",
    "GAD", "GAE", "GAG", "GAL", "GAM", "GAN", "GAP", "GAR", "GAS", "GAT",
    "GAY", "GED", "GEE", "GEL", "GEM", "GEN", "GET", "GEY", "GHI", "GIB",
    "GID", "GIE", "GIG", "GIN", "GIP", "GIT", "GNU", "GOA", "GOB", "GOD",
    "GOO", "GOR", "GOS", "GOT", "GOX", "GOY", "GUL", "GUM", "GUN", "GUT",
    "GUV", "GUY", "GYM", "GYP", "HAD", "HAE", "HAG", "HAH", "HAJ", "HAM",
    "HAO", "HAP", "HAS", "HAT", "HAW", "HAY", "HEH", "HEM", "HEN", "HEP",
    "HER", "HES", "HET", "HEW", "HEX", "HEY", "HIC", "HID", "HIE", "HIM",
    "HIN", "HIP", "HIS", "HIT", "HMM", "HOB", "HOD", "HOG", "HON", "HOP",
    "HOT", "HOW", "HOY", "HUB", "HUE", "HUG", "HUH", "HUM", "HUN", "HUP",
    "HUT", "HYP", "ICE", "ICH", "ICK", "ICY", "IDS", "IFF", "IFS", "IGG",
    "ILK", "ILL", "IMP", "INK", "INN", "INS", "ION", "IRE", "IRK", "ISM",
    "ITS", "IVY", "JAB", "JAG", "JAM", "JAR", "JAW", "JAY", "JEE", "JET",
    "JEU", "JEW", "JIB", "JIG", "JIN", "JOB", "JOE", "JOG", "JOT", "JOW",
    "JOY", "JUG", "JUN", "JUS", "JUT", "KAB", "KAE", "KAF", "KAS", "KAT",
    "KAY", "KEA", "KEF", "KEG", "KEN", "KEP", "KEX", "KEY", "KHI", "KID",
    "KIF", "KIN", "KIP", "KIR", "KIS", "KIT", "KOA", "KOB", "KOI", "KOP",
    "KOR", "KOS", "KUE", "KYE", "LAB", "LAC", "LAD", "LAG", "LAM", "LAP",
    "LAR", "LAS", "LAT", "LAV", "LAW", "LAX", "LAY", "LEA", "LED", "LEE",
    "LEG", "LEI", "LEK", "LET", "LEU", "LEV", "LEX", "LEY", "LEZ", "LIB",
    "LID", "LIE", "LIN", "LIP", "LIS", "LIT", "LOB", "LOG", "LOO", "LOP",
    "LOT", "LOW", "LOX", "LUG", "LUM", "LUV", "LUX", "LYE", "MAC", "MAD",
    "MAE", "MAG", "MAN", "MAP", "MAR", "MAS", "MAT", "MAW", "MAX", "MAY",
    "MED", "MEG", "MEL", "MEM", "MEN", "MET", "MEW", "MHO", "MIB", "MIC",
    "MID", "MIG", "MIL", "MIM", "MIR", "MIS", "MIX", "MOA", "MOB", "MOC",
    "MOD", "MOG", "MOL", "MOM", "MON", "MOO", "MOP", "MOR", "MOS", "MOT",
    "MOW", "MUD", "MUG", "MUM", "MUN", "MUS", "MUT", "MYC", "NAB", "NAE",
    "NAG", "NAH", "NAM", "NAN", "NAP", "NAW", "NAY", "NEB", "NEE", "NET",
    "NEW", "NIB", "NIL", "NIM", "NIP", "NIT", "NIX", "NOB", "NOD", "NOG",
    "NOH", "NOM", "NOO", "NOR", "NOS", "NOT", "NOW", "NTH", "NUB", "NUN",
    "NUS", "NUT", "OAF", "OAK", "OAR", "OAT", "OBA", "OBE", "OBI", "OCA",
    "ODA", "ODD", "ODE", "ODS", "OES", "OFF", "OFT", "OHM", "OHO", "OHS",
    "OIL", "OKA", "OKE", "OLD", "OLE", "OMS", "ONE", "ONO", "ONS", "OOH",
    "OOT", "OPE", "OPS", "OPT", "ORA", "ORB", "ORC", "ORE", "ORS", "ORT",
    "OSE", "OUD", "OUR", "OUT", "OVA", "OWE", "OWL", "OWN", "OXO", "OXY",
    "PAC", "PAD", "PAH", "PAL", "PAM", "PAN", "PAP", "PAR", "PAS", "PAT",
    "PAW", "PAX", "PAY", "PEA", "PEC", "PED", "PEE", "PEG", "PEH", "PEN",
    "PEP", "PER", "PES", "PET", "PEW", "PHI", "PHT", "PIA", "PIC", "PIE",
    "PIG", "PIN", "PIP", "PIS", "PIT", "PIU", "PIX", "PLY", "POD", "POH",
    "POI", "POL", "POM", "POO", "POP", "POT", "POW", "POX", "PRO", "PRY",
    "PSI", "PST", "PUB", "PUD", "PUG", "PUL", "PUN", "PUP", "PUR", "PUS",
    "PUT", "PYA", "PYE", "PYX", "QAT", "QIS", "QUA", "RAD", "RAG", "RAH",
    "RAI", "RAJ", "RAM", "RAN", "RAP", "RAS", "RAT", "RAW", "RAX", "RAY",
    "REB", "REC", "RED", "REE", "REF", "REG", "REI", "REM", "REP", "RES",
    "RET", "REV", "REX", "RHO", "RIA", "RIB", "RID", "RIF", "RIG", "RIM",
    "RIN", "RIP", "ROB", "ROC", "ROD", "ROE", "ROM", "ROT", "ROW", "RUB",
    "RUE", "RUG", "RUM", "RUN", "RUT", "RYA", "RYE", "SAB", "SAC", "SAD",
    "SAE", "SAG", "SAL", "SAP", "SAT", "SAU", "SAW", "SAX", "SAY", "SEA",
    "SEC", "SEE", "SEG", "SEI", "SEL", "SEN", "SER", "SET", "SEW", "SHA",
    "SHE", "SHH", "SHY", "SIB", "SIC", "SIM", "SIN", "SIP", "SIR", "SIS",
    "SIT", "SIX", "SKA", "SKI", "SKY", "SLY", "SOB", "SOD", "SOL", "SOM",
    "SON", "SOP", "SOS", "SOT", "SOU", "SOW", "SOX", "SOY", "SPA", "SPY",
    "SRI", "STY", "SUB", "SUD", "SUE", "SUM", "SUN", "SUP", "SUQ", "SYN",
    "TAB", "TAD", "TAE", "TAG", "TAJ", "TAM", "TAN", "TAO", "TAP", "TAR",
    "TAS", "TAT", "TAU", "TAV", "TAW", "TAX", "TEA", "TED", "TEE", "TEG",
    "TEL", "TEN", "TET", "TEW", "THE", "THO", "THY", "TIC", "TIE", "TIL",
    "TIN", "TIP", "TIS", "TIT", "TOD", "TOE", "TOG", "TOM", "TON", "TOO",
    "TOP", "TOR", "TOT", "TOW", "TOY", "TRY", "TSK", "TUB", "TUG", "TUI",
    "TUN", "TUP", "TUT", "TUX", "TWA", "TWO", "TYE", "UDO", "UGH", "UKE",
    "ULU", "UMM", "UMP", "UNS", "UPO", "UPS", "URB", "URD", "URN", "URP",
    "USE", "UTA", "UTE", "UTS", "VAC", "VAN", "VAR", "VAS", "VAT", "VAU",
    "VAV", "VAW", "VEE", "VEG", "VET", "VEX", "VIA", "VID", "VIE", "VIG",
    "VIM", "VIS", "VOE", "VOW", "VOX", "VUG", "VUM", "WAB", "WAD", "WAE",
    "WAG", "WAN", "WAP", "WAR", "WAS", "WAT", "WAW", "WAX", "WAY", "WEB",
    "WED", "WEE", "WEN", "WET", "WHA", "WHO", "WHY", "WIG", "WIN", "WIS",
    "WIT", "WIZ", "WOE", "WOG", "WOK", "WON", "WOO", "WOP", "WOS", "WOT",
    "WOW", "WRY", "WUD", "WYE", "WYN", "XIS", "YAH", "YAK", "YAM", "YAP",
    "YAR", "YAW", "YAY", "YEA", "YEH", "YEN", "YEP", "YES", "YET", "YEW",
    "YID", "YIN", "YIP", "YOB", "YOD", "YOK", "YOM", "YON", "YOU", "YOW",
    "YUK", "YUM", "YUP", "ZAG", "ZAP", "ZAS", "ZAX", "ZED", "ZEE", "ZEK",
    "ZEP", "ZIG", "ZIN", "ZIP", "ZIT", "ZOA", "ZOO", "ZUZ", "ZZZ",
}
# Keep well-known everyday 3-letter words allowed as targets!
FRIENDLY_3 = {
    "ACT", "ADD", "AGE", "AGO", "AID", "AIM", "AIR", "ALE", "ALL", "AND",
    "ANT", "ANY", "APE", "APT", "ARC", "ARE", "ARK", "ARM", "ART", "ASH",
    "ASK", "ATE", "AWE", "AXE", "BAD", "BAG", "BAN", "BAR", "BAT", "BAY",
    "BED", "BEE", "BEG", "BET", "BIB", "BID", "BIG", "BIN", "BIT", "BOA",
    "BOB", "BOG", "BOW", "BOX", "BOY", "BUD", "BUG", "BUN", "BUS", "BUT",
    "BUY", "BYE", "CAB", "CAM", "CAN", "CAP", "CAR", "CAT", "CAW", "COB",
    "COD", "COG", "COP", "COT", "COW", "COY", "CRY", "CUB", "CUE", "CUP",
    "CUR", "CUT", "DAB", "DAD", "DAM", "DAN", "DAY", "DEN", "DEW", "DID",
    "DIE", "DIG", "DIM", "DIN", "DIP", "DOE", "DOG", "DON", "DOT", "DRY",
    "DUB", "DUE", "DUG", "DUO", "DYE", "EAR", "EAT", "EBB", "EEL", "EGG",
    "EGO", "ELF", "ELK", "ELM", "END", "ERA", "ERR", "EVE", "EWE", "EYE",
    "FAB", "FAD", "FAN", "FAR", "FAT", "FAX", "FED", "FEE", "FEW", "FIB",
    "FIG", "FIN", "FIR", "FIT", "FIX", "FLU", "FLY", "FOB", "FOE", "FOG",
    "FOR", "FOX", "FRY", "FUN", "FUR", "GAB", "GAG", "GAP", "GAS", "GEL",
    "GEM", "GET", "GIG", "GIN", "GNU", "GOT", "GUM", "GUT", "GUY", "GYM",
    "HAD", "HAM", "HAS", "HAT", "HAY", "HEM", "HEN", "HER", "HEW", "HEX",
    "HEY", "HID", "HIM", "HIP", "HIS", "HIT", "HOG", "HOP", "HOT", "HOW",
    "HUB", "HUE", "HUG", "HUM", "HUT", "ICE", "ICY", "ILL", "IMP", "INK",
    "INN", "ION", "IRE", "IRK", "IVY", "JAB", "JAG", "JAM", "JAR", "JAW",
    "JAY", "JET", "JIG", "JOB", "JOG", "JOT", "JOY", "JUG", "JUT", "KEG",
    "KEN", "KEY", "KID", "KIN", "KIT", "LAB", "LAD", "LAG", "LAP", "LAW",
    "LAX", "LAY", "LEA", "LED", "LEG", "LET", "LID", "LIE", "LIP", "LIT",
    "LOB", "LOG", "LOP", "LOT", "LOW", "LUG", "MAD", "MAN", "MAP", "MAR",
    "MAT", "MAW", "MAX", "MAY", "MEN", "MET", "MEW", "MID", "MIX", "MOB",
    "MOD", "MOM", "MOP", "MOW", "MUD", "MUG", "MUM", "NAB", "NAG", "NAP",
    "NAY", "NET", "NEW", "NIB", "NIL", "NIP", "NIT", "NOD", "NOR", "NOT",
    "NOW", "NUB", "NUN", "NUT", "OAF", "OAK", "OAR", "OAT", "ODD", "ODE",
    "OFF", "OFT", "OHM", "OIL", "OLD", "ONE", "OPT", "ORB", "ORE", "OUR",
    "OUT", "OVA", "OWE", "OWL", "OWN", "PAD", "PAL", "PAN", "PAP", "PAR",
    "PAT", "PAW", "PAY", "PEA", "PEG", "PEN", "PEP", "PER", "PET", "PEW",
    "PIE", "PIG", "PIN", "PIT", "PLY", "POD", "POP", "POT", "POW", "PRO",
    "PRY", "PUB", "PUG", "PUN", "PUP", "PUT", "RAD", "RAG", "RAM", "RAN",
    "RAP", "RAT", "RAW", "RAY", "RED", "REF", "REP", "RIB", "RID", "RIG",
    "RIM", "RIP", "ROB", "ROD", "ROE", "ROT", "ROW", "RUB", "RUE", "RUG",
    "RUM", "RUN", "RUT", "RYE", "SAC", "SAD", "SAG", "SAP", "SAT", "SAW",
    "SAY", "SEA", "SEE", "SET", "SEW", "SHE", "SHY", "SIN", "SIP", "SIR",
    "SIT", "SIX", "SKI", "SKY", "SLY", "SOB", "SOD", "SON", "SOP", "SOT",
    "SOW", "SOY", "SPA", "SPY", "STY", "SUB", "SUE", "SUM", "SUN", "SUP",
    "TAB", "TAD", "TAG", "TAN", "TAP", "TAR", "TAX", "TEA", "TEE", "TEN",
    "THE", "THY", "TIC", "TIE", "TIN", "TIP", "TOE", "TOG", "TON", "TOO",
    "TOP", "TOT", "TOW", "TOY", "TRY", "TUB", "TUG", "TWO", "URN", "USE",
    "VAN", "VAT", "VET", "VEX", "VIA", "VIE", "VOW", "WAD", "WAG", "WAN",
    "WAR", "WAS", "WAX", "WAY", "WEB", "WED", "WEE", "WET", "WHO", "WHY",
    "WIG", "WIN", "WIT", "WOE", "WOK", "WON", "WOO", "WOW", "WRY", "YAK",
    "YAM", "YAP", "YAW", "YEA", "YES", "YET", "YEW", "YIN", "YOU", "YUM",
    "ZAG", "ZAP", "ZEN", "ZIG", "ZIP", "ZIT", "ZOO",
}
AWKWARD_TARGETS -= FRIENDLY_3


def is_clean(word: str) -> bool:
    if word in BLOCKED_WORDS:
        return False
    for sub in BLOCKED_SUBSTRINGS:
        if sub in word:
            return False
    return True


def clean_definition(raw: str) -> str:
    s = re.sub(r"\s+", " ", raw.strip())
    # Strip archaic Webster bracket notes if long
    if len(s) > 140:
        # Try first sentence or semicolon clause
        for sep in (". ", "; "):
            idx = s.find(sep)
            if 20 <= idx <= 135:
                s = s[: idx + 1]
                break
        if len(s) > 140:
            s = s[:137].rstrip() + "..."
    return s


def load_dictionaries():
    print("Loading raw dictionaries...")
    with open(os.path.join(RAW_DIR, "enable1.txt"), encoding="utf-8") as f:
        enable1 = {w.strip().upper() for w in f if w.strip().isalpha() and 3 <= len(w.strip()) <= 8}
    with open(os.path.join(RAW_DIR, "popular.txt"), encoding="utf-8") as f:
        popular_list = [w.strip().upper() for w in f if w.strip().isalpha() and 3 <= len(w.strip()) <= 8]
    with open(os.path.join(RAW_DIR, "webster.json"), encoding="utf-8") as f:
        webster_raw = json.load(f)

    popular_clean = [w for w in popular_list if w in enable1 and is_clean(w)]
    popular_set = set(popular_clean)
    bonus_set = {w for w in (enable1 | popular_set) if is_clean(w)}

    # Build clean definitions map for bonus & target words
    defs = {}
    for k, v in webster_raw.items():
        ku = k.strip().upper()
        if ku in bonus_set and isinstance(v, str) and v.strip():
            defs[ku] = clean_definition(v)

    # Target words exclude awkward 3-letter Scrabble oddities, and include FRIENDLY_3 present in enable1
    target_set_raw = {
        w for w in popular_clean
        if not (len(w) == 3 and w in AWKWARD_TARGETS)
    }
    for w in FRIENDLY_3:
        if w in enable1 and is_clean(w):
            target_set_raw.add(w)
    target_words = sorted(target_set_raw)
    print(f"Clean targets: {len(target_words)}, Clean bonus dict: {len(bonus_set)}, Definitions: {len(defs)}")
    return target_words, target_set_raw, bonus_set, defs


def can_form(word_counter: Counter, wheel_counter: Counter) -> bool:
    for ch, cnt in word_counter.items():
        if wheel_counter[ch] < cnt:
            return False
    return True


def build_crossword(words: list[str], max_dim: int = 11, rng: random.Random = None) -> tuple[int, int, list[tuple[str, int, int, str]]] | None:
    """
    Constructs a valid connected crossword grid for `words`.
    Ensures:
      1. Intersecting words share matching letters.
      2. No invalid adjacent parallel runs (every maximal H/V run of len >= 2 is a placed word).
      3. Single connected component.
      4. Fits within max_dim x max_dim.
    Returns (rows, cols, [(word, r, c, 'H'|'V'), ...]) or None.
    """
    if len(words) < 2:
        return None
    # Sort longest first, slight shuffle among equal lengths for variety
    ordered = sorted(words, key=lambda w: (-len(w), rng.random() if rng else 0.0))

    best_layout = None
    best_score = -1e9

    # Try up to 4 different anchor orientations / word orders
    for attempt in range(4):
        if attempt > 0 and rng:
            ordered = sorted(words, key=lambda w: (-len(w), rng.random()))
        grid = {}  # (r, c) -> char
        placed = []  # (word, r, c, dir)
        placed_set = set()

        w0 = ordered[0]
        d0 = "H" if attempt % 2 == 0 else "V"
        for idx, ch in enumerate(w0):
            rr, cc = (0, idx) if d0 == "H" else (idx, 0)
            grid[(rr, cc)] = ch
        placed.append((w0, 0, 0, d0))
        placed_set.add(w0)

        remaining = list(ordered[1:])
        progress = True
        while remaining and progress:
            progress = False
            best_cand = None
            best_cand_score = -1e9

            for w in remaining:
                # Try intersecting with already-placed grid cells
                for wi, ch in enumerate(w):
                    for (gr, gc), gch in grid.items():
                        if gch != ch:
                            continue
                        for d in ("H", "V"):
                            sr = gr if d == "H" else gr - wi
                            sc = gc - wi if d == "H" else gc
                            if not _can_place(grid, w, sr, sc, d, max_dim):
                                continue
                            # Score compactness + intersection count
                            intersections = _count_intersections(grid, w, sr, sc, d)
                            if intersections == 0:
                                continue
                            min_r = min(min(r for r, _ in grid), sr)
                            max_r = max(max(r for r, _ in grid), sr + (0 if d == "H" else len(w) - 1))
                            min_c = min(min(c for _, c in grid), sc)
                            max_c = max(max(c for _, c in grid), sc + (len(w) - 1 if d == "H" else 0))
                            span = max(max_r - min_r + 1, max_c - min_c + 1)
                            area = (max_r - min_r + 1) * (max_c - min_c + 1)
                            score = intersections * 25.0 - area * 0.4 - span * 1.5
                            if score > best_cand_score:
                                best_cand_score = score
                                best_cand = (w, sr, sc, d)

            if best_cand is not None:
                w, sr, sc, d = best_cand
                for idx, ch in enumerate(w):
                    rr = sr if d == "H" else sr + idx
                    cc = sc + idx if d == "H" else sc
                    grid[(rr, cc)] = ch
                placed.append((w, sr, sc, d))
                placed_set.add(w)
                remaining.remove(w)
                progress = True

        if not remaining:
            # Normalize coordinates to (0, 0)
            min_r = min(r for r, _ in grid)
            min_c = min(c for _, c in grid)
            max_r = max(r for r, _ in grid)
            max_c = max(c for _, c in grid)
            rows = max_r - min_r + 1
            cols = max_c - min_c + 1
            norm_placed = [(w, r - min_r, c - min_c, d) for (w, r, c, d) in placed]
            if rows <= max_dim and cols <= max_dim and validate_layout(rows, cols, norm_placed):
                aspect_pen = abs(rows - cols) * 4.0
                layout_score = -rows * cols - aspect_pen
                if layout_score > best_score:
                    best_score = layout_score
                    best_layout = (rows, cols, norm_placed)

    return best_layout


def _can_place(grid: dict, word: str, sr: int, sc: int, d: str, max_dim: int) -> bool:
    dr, dc = (0, 1) if d == "H" else (1, 0)
    pr, pc = (1, 0) if d == "H" else (0, 1)  # perpendicular
    n = len(word)

    # Check cell before start and after end must be empty (prevents merging words)
    if (sr - dr, sc - dc) in grid or (sr + n * dr, sc + n * dc) in grid:
        return False

    # Bounding check against existing grid
    min_r = min((r for r, _ in grid), default=sr)
    max_r = max((r for r, _ in grid), default=sr)
    min_c = min((c for _, c in grid), default=sc)
    max_c = max((c for _, c in grid), default=sc)
    er, ec = sr + (n - 1) * dr, sc + (n - 1) * dc
    if max(max_r, er) - min(min_r, sr) + 1 > max_dim:
        return False
    if max(max_c, ec) - min(min_c, sc) + 1 > max_dim:
        return False

    for i, ch in enumerate(word):
        rr = sr + i * dr
        cc = sc + i * dc
        existing = grid.get((rr, cc))
        if existing is not None:
            if existing != ch:
                return False
            # Also ensure this cell isn't already part of a word in the SAME direction
            # (guaranteed by before/after empty check if not overlapping identically,
            #  but let's check both neighbors along d weren't both filled unless intersecting)
            if (rr - dr, cc - dc) in grid or (rr + dr, cc + dc) in grid:
                # Could be adjacent parallel word touching along same axis! Reject to be safe
                return False
        else:
            # Perpendicular neighbors must be empty if this cell is newly placed
            if (rr - pr, cc - pc) in grid or (rr + pr, cc + pc) in grid:
                return False
    return True


def _count_intersections(grid: dict, word: str, sr: int, sc: int, d: str) -> int:
    dr, dc = (0, 1) if d == "H" else (1, 0)
    return sum(1 for i in range(len(word)) if (sr + i * dr, sc + i * dc) in grid)


def validate_layout(rows: int, cols: int, placed: list[tuple[str, int, int, str]]) -> bool:
    if len(placed) < 2:
        return False
    grid = {}
    placed_words = set()
    for w, r, c, d in placed:
        if w in placed_words:
            return False
        placed_words.add(w)
        dr, dc = (0, 1) if d == "H" else (1, 0)
        for i, ch in enumerate(w):
            rr, cc = r + i * dr, c + i * dc
            if not (0 <= rr < rows and 0 <= cc < cols):
                return False
            if (rr, cc) in grid and grid[(rr, cc)] != ch:
                return False
            grid[(rr, cc)] = ch

    # Every maximal H and V contiguous run of length >= 2 must be in placed
    expected_runs = {(w, r, c, d) for (w, r, c, d) in placed}
    found_runs = set()
    # Horizontal runs
    for r in range(rows):
        c = 0
        while c < cols:
            if (r, c) in grid:
                start = c
                chars = []
                while c < cols and (r, c) in grid:
                    chars.append(grid[(r, c)])
                    c += 1
                if len(chars) >= 2:
                    found_runs.add(("".join(chars), r, start, "H"))
            else:
                c += 1
    # Vertical runs
    for c in range(cols):
        r = 0
        while r < rows:
            if (r, c) in grid:
                start = r
                chars = []
                while r < rows and (r, c) in grid:
                    chars.append(grid[(r, c)])
                    r += 1
                if len(chars) >= 2:
                    found_runs.add(("".join(chars), start, c, "V"))
            else:
                r += 1

    if found_runs != expected_runs:
        return False

    # Connectivity check via BFS
    start_cell = next(iter(grid))
    visited = {start_cell}
    queue = [start_cell]
    while queue:
        cr, cc = queue.pop()
        for nr, nc in ((cr - 1, cc), (cr + 1, cc), (cr, cc - 1), (cr, cc + 1)):
            if (nr, nc) in grid and (nr, nc) not in visited:
                visited.add((nr, nc))
                queue.append((nr, nc))
    return len(visited) == len(grid)


def generate_levels(target_words: list[str], target_set: set[str]):
    rng = random.Random(20261207)
    counters = {w: Counter(w) for w in target_words}

    # Index targets by length and letter multiset
    by_len = defaultdict(list)
    by_sig = defaultdict(list)
    for w in target_words:
        by_len[len(w)].append(w)
        by_sig["".join(sorted(w))].append(w)

    # Precompute words by length <= 8 for fast subword lookup using signature / first letter
    # Group all target words by length
    targets_by_len = {l: by_len[l] for l in range(3, 9)}

    def find_subwords(wheel_str: str, min_wlen: int = 3) -> list[str]:
        wc = Counter(wheel_str)
        res = []
        for l in range(min_wlen, len(wheel_str) + 1):
            for w in targets_by_len[l]:
                if can_form(counters[w], wc):
                    res.append(w)
        return res

    # Curated Levels 1..5 for smooth tutorial progression
    curated_wheels = [
        ("CAT", ["CAT", "ACT"]),
        ("EAT", ["EAT", "TEA", "ATE"]),
        ("ART", ["ART", "RAT", "TAR"]),
        ("TAP", ["TAP", "PAT", "APT"]),
        ("NOW", ["NOW", "WON", "OWN"]),
    ]

    levels = []
    used_puzzle_sigs = set()
    used_wheel_multisets = set()

    # Build curated 1..5
    for lvl_idx, (wheel, words) in enumerate(curated_wheels, start=1):
        assert all(w in target_set for w in words), f"Missing curated word in {words}"
        layout = build_crossword(words, max_dim=8, rng=rng)
        assert layout is not None, f"Failed curated layout {lvl_idx}"
        rows, cols, placed = layout
        wsig = "".join(sorted(wheel))
        psig = (wsig, tuple(sorted(words)))
        used_puzzle_sigs.add(psig)
        used_wheel_multisets.add(wsig)
        # Deterministic wheel order
        letters = list(wheel)
        rng.shuffle(letters)
        levels.append((lvl_idx, "".join(letters), rows, cols, placed))

    # Candidate pools by wheel length
    # For 3-letter wheels, pick multisets with >= 2 words
    sigs_3 = [s for s in by_sig if len(s) == 3 and len(by_sig[s]) >= 2]
    rng.shuffle(sigs_3)

    # For 4..8 letters, collect unique multisets shuffled deterministically
    sigs_by_len = {}
    for l in range(4, 9):
        sigs = [s for s in by_sig if len(s) == l]
        # Prefer multisets where base word is cleaner/common (already from popular.txt)
        rng.shuffle(sigs)
        sigs_by_len[l] = sigs

    # Fallback pool of 6-8 letter combinations generated by combining 2 short words if needed
    # (just in case, though we have 11,500+ unique 6-8 multisets already!)
    cursors = {l: 0 for l in range(3, 9)}
    sigs_by_len[3] = sigs_3

    def difficulty_spec(level: int):
        """
        Matches specification:
          1-20: 3 letters
          21-50: 3-4 letters
          51-150: 4-5 letters
          151-300: 5-6 letters
          301-1000: 5-7 letters
          1001-5100: 6-8 letters
        """
        if level <= 20:
            return 3, 2, 3, 7
        elif level <= 50:
            wlen = 3 if (level % 3 == 0 and cursors[3] < len(sigs_by_len[3])) else 4
            return wlen, 3, 5, 8
        elif level <= 150:
            wlen = 4 if level < 90 else 5
            return wlen, 4, 6, 9
        elif level <= 300:
            wlen = 5 if level < 215 else 6
            return wlen, 5, 8, 10
        elif level <= 1000:
            if level < 520:
                wlen = 5
            elif level < 780:
                wlen = 6
            else:
                wlen = 7
            return wlen, 6, 10, 11
        else:
            # 1001..5100: 6-8 letters, ramping word count 7..13
            if level < 2100:
                wlen = 6 if (level % 3 != 0) else 7
                min_w, max_w = 7, 10
            elif level < 3600:
                wlen = 7 if (level % 3 != 0) else 8
                min_w, max_w = 8, 12
            else:
                wlen = 8 if (level % 4 != 0) else 7
                min_w, max_w = 9, 13
            return wlen, min_w, max_w, 12

    t0 = time.time()
    TARGET_COUNT = 5100
    for lvl in range(6, TARGET_COUNT + 1):
        wlen, min_w, max_w, max_dim = difficulty_spec(lvl)
        found = None

        # Try primary length, then adjacent allowed lengths if exhausted
        try_lens = [wlen]
        if wlen == 3:
            try_lens.append(4)
        elif wlen == 5 and lvl <= 1000:
            try_lens.extend([6, 7])
        elif wlen == 6 and lvl > 1000:
            try_lens.extend([7, 8])
        elif wlen == 7:
            try_lens.extend([8, 6])
        elif wlen == 8:
            try_lens.extend([7, 6])

        for tl in try_lens:
            pool = sigs_by_len[tl]
            while cursors[tl] < len(pool):
                sig = pool[cursors[tl]]
                cursors[tl] += 1
                if sig in used_wheel_multisets:
                    continue
                subwords = find_subwords(sig, min_wlen=3)
                if len(subwords) < min_w:
                    continue

                # Ensure at least one full-length base word is included!
                base_words = [w for w in subwords if len(w) == tl]
                if not base_words:
                    continue
                chosen_base = rng.choice(base_words)
                others = [w for w in subwords if w != chosen_base]
                # Prefer a balanced mix of lengths
                rng.shuffle(others)
                others.sort(key=lambda w: (-len(w), rng.random()))

                target_cnt = min(len(subwords), rng.randint(min_w, max_w))
                picked = [chosen_base] + others[: target_cnt - 1]
                psig = (sig, tuple(sorted(picked)))
                if psig in used_puzzle_sigs:
                    continue

                layout = build_crossword(picked, max_dim=max_dim, rng=rng)
                if layout is None and len(picked) > min_w:
                    # Trim 1-2 words and retry
                    picked = picked[: max(min_w, len(picked) - 2)]
                    layout = build_crossword(picked, max_dim=max_dim, rng=rng)
                if layout is not None:
                    rows, cols, placed = layout
                    used_puzzle_sigs.add((sig, tuple(sorted(w for w, _, _, _ in placed))))
                    used_wheel_multisets.add(sig)
                    letters = list(sig)
                    rng.shuffle(letters)
                    found = (lvl, "".join(letters), rows, cols, placed)
                    break
            if found is not None:
                break

        if found is None:
            raise RuntimeError(f"Could not generate level {lvl} with spec {wlen}, cursors={cursors}")
        levels.append(found)
        if lvl % 500 == 0:
            print(f"Generated {lvl}/{TARGET_COUNT} levels in {time.time() - t0:.1f}s")

    print(f"Finished generating {len(levels)} levels in {time.time() - t0:.1f}s")
    return levels


def validate_all_levels(levels, target_set):
    print("Validating all levels...")
    seen_puzzles = set()
    for lvl, wheel, rows, cols, placed in levels:
        assert 3 <= len(wheel) <= 8, f"Level {lvl} bad wheel len {wheel}"
        wc = Counter(wheel)
        words = [w for w, _, _, _ in placed]
        assert len(words) >= 2, f"Level {lvl} too few words"
        for w in words:
            assert w in target_set, f"Level {lvl} invalid word {w}"
            assert can_form(Counter(w), wc), f"Level {lvl} unformable {w} from {wheel}"
        assert validate_layout(rows, cols, placed), f"Level {lvl} invalid grid"
        key = ("".join(sorted(wheel)), tuple(sorted(words)))
        assert key not in seen_puzzles, f"Duplicate puzzle at {lvl}"
        seen_puzzles.add(key)

        # Check difficulty bands
        if lvl <= 20:
            assert len(wheel) == 3, f"Lv {lvl} expected 3 letters, got {len(wheel)}"
        elif lvl <= 50:
            assert 3 <= len(wheel) <= 4, f"Lv {lvl} expected 3-4 letters"
        elif lvl <= 150:
            assert 4 <= len(wheel) <= 5, f"Lv {lvl} expected 4-5 letters"
        elif lvl <= 300:
            assert 5 <= len(wheel) <= 6, f"Lv {lvl} expected 5-6 letters"
        elif lvl <= 1000:
            assert 5 <= len(wheel) <= 7, f"Lv {lvl} expected 5-7 letters"
        else:
            assert 6 <= len(wheel) <= 8, f"Lv {lvl} expected 6-8 letters"
    print(f"ALL {len(levels)} LEVELS PASSED STRICT VALIDATION!")


def write_assets(target_set, bonus_set, defs, levels):
    # 1. dictionary.wcx
    dict_path = os.path.join(ASSETS_DIR, "dictionary.wcx")
    lines = []
    for w in sorted(bonus_set):
        tier = "0" if (w in target_set and len(w) <= 5) else ("1" if w in target_set else "2")
        lines.append(f"{w}\t{tier}")
    with gzip.open(dict_path, "wb", compresslevel=9) as gz:
        gz.write("\n".join(lines).encode("utf-8"))
    print(f"Wrote {dict_path}: {os.path.getsize(dict_path) // 1024} KB ({len(lines)} words)")

    # 2. definitions.wcx (26 A-Z gzipped buckets with offset table)
    defs_path = os.path.join(ASSETS_DIR, "definitions.wcx")
    buckets = [[] for _ in range(26)]
    for w, d in sorted(defs.items()):
        idx = ord(w[0]) - ord("A")
        if 0 <= idx < 26:
            d_clean = d.replace("\t", " ").replace("\n", " ")
            buckets[idx].append(f"{w}\t{d_clean}")
    comp_buckets = [gzip.compress("\n".join(b).encode("utf-8"), compresslevel=9) for b in buckets]
    header_size = 4 + 26 * 8
    offset = header_size
    with open(defs_path, "wb") as f:
        f.write(b"WCXD")
        for cb in comp_buckets:
            f.write(struct.pack(">II", offset, len(cb)))
            offset += len(cb)
        for cb in comp_buckets:
            f.write(cb)
    print(f"Wrote {defs_path}: {os.path.getsize(defs_path) // 1024} KB ({len(defs)} definitions)")

    # 3. levels.wcx (100 levels per gzipped block with random-access table)
    levels_path = os.path.join(ASSETS_DIR, "levels.wcx")
    block_size = 100
    blocks = []
    for i in range(0, len(levels), block_size):
        chunk = levels[i : i + block_size]
        chunk_lines = []
        for lvl, wheel, rows, cols, placed in chunk:
            w_str = ",".join(f"{w}:{r}:{c}:{d}" for w, r, c, d in placed)
            chunk_lines.append(f"{lvl}|{wheel}|{rows}|{cols}|{w_str}")
        blocks.append(gzip.compress("\n".join(chunk_lines).encode("utf-8"), compresslevel=9))

    header_size = 4 + 4 + 4 + len(blocks) * 8
    offset = header_size
    with open(levels_path, "wb") as f:
        f.write(b"WCXL")
        f.write(struct.pack(">II", len(levels), len(blocks)))
        for b in blocks:
            f.write(struct.pack(">II", offset, len(b)))
            offset += len(b)
        for b in blocks:
            f.write(b)
    print(f"Wrote {levels_path}: {os.path.getsize(levels_path) // 1024} KB ({len(levels)} levels in {len(blocks)} blocks)")


if __name__ == "__main__":
    target_words, target_set, bonus_set, defs = load_dictionaries()
    levels = generate_levels(target_words, target_set)
    validate_all_levels(levels, target_set)
    write_assets(target_set, bonus_set, defs, levels)
