"""IUGS-grounded reference mapping for the 35-name answer vocabulary.

All assignments follow Le Maitre et al. (2002), IUGS Subcommission, 2nd ed.
Page numbers refer to the printed book.

ROOT   : IUGS root name after removing mineral qualifiers, textural terms and
         glass prefixes (p. 4, qualifier rule 1: a qualified name "must still be"
         the root rock) and after applying IUGS synonyms (diabase = dolerite, p. 5;
         charnockite = orthopyroxene granite, Table 2.10, p. 20; lherzolite is a
         subdivision of the pyroxene-peridotite field, Fig. 2.9, p. 28).
GROUP  : compositional group of the IUGS provisional "field" classification
         (Fig. 2.10, p. 29, plutonic; Fig. 2.19, p. 39, volcanic). Plutonic and
         volcanic equivalents are merged so that GROUP is independent of grain
         size. Non-QAPF rocks follow the IUGS hierarchy (p. 6): ultramafic rocks
         with M >= 90 (Fig. 2.9), lamprophyres (Table 2.9), kimberlite (sect. 2.6).
SETTING: grain-size / emplacement class implied by the name: plutonic
         (phaneritic, p. 3), hypabyssal (dolerite "intermediate in grain size
         between basalt and gabbro", glossary; porphyry; lamprophyres "normally
         occur as dykes", p. 19; kimberlite), volcanic (aphanitic or glassy, p. 3).
ESSENTIAL: mineral classes required by the IUGS definition of the name.
"""

GROUPS = [  # display order (felsic -> ultramafic -> special)
    ("granitoid", "Granitoid / rhyolitoid–dacitoid"),
    ("syenitoid", "Syenitoid / trachytoid"),
    ("foidsyenitoid", "Foid syenitoid / phonolitoid"),
    ("foidolite", "Foidolite / foiditoid"),
    ("dioritoid", "Dioritoid / andesitoid"),
    ("gabbroid", "Gabbroid / basaltoid"),
    ("anorthosite", "Anorthosite"),
    ("peridotite", "Peridotite (M ≥ 90)"),
    ("pyroxenite", "Pyroxenite (M ≥ 90)"),
    ("lamprophyre", "Lamprophyre"),
    ("kimberlite", "Kimberlite"),
]

Q, A, P, F = "quartz", "alkali feldspar", "plagioclase", "feldspathoid"
MI, AM, PX, OL = "mica", "amphibole", "pyroxene", "olivine"
MINERALS = [P, A, Q, F, MI, AM, PX, OL]

#               name                              root                 group            setting       essential
VOCAB = {
    "granite":                          ("granite",            "granitoid",     "plutonic",   {Q, A, P}),
    "biotite granite":                  ("granite",            "granitoid",     "plutonic",   {Q, A, P, MI}),
    "muscovite granite":                ("granite",            "granitoid",     "plutonic",   {Q, A, P, MI}),
    "charnockite":                      ("granite",            "granitoid",     "plutonic",   {Q, A, P, PX}),
    "granite porphyry":                 ("granite",            "granitoid",     "hypabyssal", {Q, A, P}),
    "pegmatite":                        ("pegmatite",          "granitoid",     "plutonic",   set()),
    "granodiorite":                     ("granodiorite",       "granitoid",     "plutonic",   {Q, P, A}),
    "rhyolite":                         ("rhyolite",           "granitoid",     "volcanic",   {Q, A}),
    "perlite":                          ("perlite",            "granitoid",     "volcanic",   set()),
    "dacite":                           ("dacite",             "granitoid",     "volcanic",   {Q, P}),
    "syenite":                          ("syenite",            "syenitoid",     "plutonic",   {A}),
    "quartz monzonite":                 ("quartz monzonite",   "syenitoid",     "plutonic",   {Q, A, P}),
    "pyroxene monzonite porphyry":      ("monzonite",          "syenitoid",     "hypabyssal", {A, P, PX}),
    "trachyte":                         ("trachyte",           "syenitoid",     "volcanic",   {A}),
    "trachyandesite":                   ("trachyandesite",     "syenitoid",     "volcanic",   {A, P}),
    "nepheline syenite":                ("nepheline syenite",  "foidsyenitoid", "plutonic",   {A, F}),
    "sodalite aegirine-augite syenite": ("sodalite syenite",   "foidsyenitoid", "plutonic",   {A, F, PX}),
    "nosean phonolite":                 ("phonolite",          "foidsyenitoid", "volcanic",   {A, F}),
    "nephelinite":                      ("nephelinite",        "foidolite",     "volcanic",   {F, PX}),
    "quartz diorite":                   ("quartz diorite",     "dioritoid",     "plutonic",   {Q, P}),
    "hornblende andesite":              ("andesite",           "dioritoid",     "volcanic",   {P, AM}),
    "gabbronorite":                     ("gabbronorite",       "gabbroid",      "plutonic",   {P, PX}),
    "diabase":                          ("dolerite",           "gabbroid",      "hypabyssal", {P, PX}),
    "olivine dolerite":                 ("dolerite",           "gabbroid",      "hypabyssal", {P, PX, OL}),
    "olivine basalt":                   ("basalt",             "gabbroid",      "volcanic",   {P, PX, OL}),
    "tholeiitic basalt":                ("basalt",             "gabbroid",      "volcanic",   {P, PX}),
    "anorthosite":                      ("anorthosite",        "anorthosite",   "plutonic",   {P}),
    "dunite":                           ("dunite",             "peridotite",    "plutonic",   {OL}),
    "lherzolite":                       ("pyroxene peridotite","peridotite",    "plutonic",   {OL, PX}),
    "pyroxene peridotite":              ("pyroxene peridotite","peridotite",    "plutonic",   {OL, PX}),
    "titanaugite pyroxenite":           ("pyroxenite",         "pyroxenite",    "plutonic",   {PX}),
    "glassy olivine pyroxenite":        ("pyroxenite",         "pyroxenite",    "volcanic",   {PX, OL}),
    "minette":                          ("minette",            "lamprophyre",   "hypabyssal", {MI, A}),
    "spessartite":                      ("spessartite",        "lamprophyre",   "hypabyssal", {AM, P}),
    "kimberlite":                       ("kimberlite",         "kimberlite",    "hypabyssal", {OL}),
}
assert len(VOCAB) == 35

# Minerals the dataset curators recorded in the groundmass column (source column H)
# that map unambiguously to the eight classes. Generic "feldspar" (长石) admits
# either feldspar class. Only cases where this adds a class not already listed
# among the major minerals are entered.
GROUNDMASS_EXTRA = {
    "dacite":   ({A}, "长石、石英隐晶质90% (feldspar–quartz cryptocrystalline groundmass)"),
    "rhyolite": ({P}, "长石、石英隐晶质90% (feldspar–quartz cryptocrystalline groundmass)"),
    "minette":  ({A}, "碱性长石70% (alkali-feldspar groundmass)"),
}

SHORT = {  # compact labels for dense figures
    "sodalite aegirine-augite syenite": "sodalite aeg.-aug. syenite",
    "pyroxene monzonite porphyry": "pyroxene monzonite porph.",
    "glassy olivine pyroxenite": "glassy olivine pyroxenite",
}
