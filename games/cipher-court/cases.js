(function(root){
'use strict';
const CASES=[
  {
    "title": "The Violet Seal",
    "brief": "A sealed design vanished during a four-minute blackout. Cross-reference access, location, and the residue report.",
    "culprit": "Mira Voss",
    "sus": [
      [
        "Mira Voss",
        "Violet badge",
        "Archive",
        "Copper dust"
      ],
      [
        "Oren Pike",
        "Amber badge",
        "Foundry",
        "Oil"
      ],
      [
        "Sela Thorn",
        "Violet badge",
        "Gallery",
        "Glass"
      ],
      [
        "Juno Hale",
        "Cyan badge",
        "Archive",
        "Ink"
      ]
    ],
    "clues": [
      {
        "text": "The thief wore a violet badge.",
        "groups": [
          [
            [
              1,
              "Violet badge"
            ]
          ]
        ]
      },
      {
        "text": "Archive sensors logged the thief during the blackout.",
        "groups": [
          [
            [
              2,
              "Archive"
            ]
          ]
        ]
      },
      {
        "text": "Copper dust was found inside the broken seal.",
        "groups": [
          [
            [
              3,
              "Copper dust"
            ]
          ]
        ]
      },
      {
        "text": "The Gallery remained fully illuminated.",
        "groups": [
          [
            [
              2,
              "Gallery",
              true
            ]
          ]
        ]
      }
    ]
  },
  {
    "title": "The Silent Lift",
    "brief": "A courier capsule was redirected from the east lift. Only one operator satisfies every authenticated trace.",
    "culprit": "Pax Neri",
    "sus": [
      [
        "Pax Neri",
        "Night shift",
        "East lift",
        "Key 7"
      ],
      [
        "Ava Kest",
        "Day shift",
        "East lift",
        "Key 2"
      ],
      [
        "Roan Mere",
        "Night shift",
        "West lift",
        "Key 7"
      ],
      [
        "Tess Arlo",
        "Night shift",
        "East lift",
        "Key 4"
      ]
    ],
    "clues": [
      {
        "text": "The redirect happened during the night shift.",
        "groups": [
          [
            [
              1,
              "Night shift"
            ]
          ]
        ]
      },
      {
        "text": "The command came from the east lift.",
        "groups": [
          [
            [
              2,
              "East lift"
            ]
          ]
        ]
      },
      {
        "text": "Authentication used Key 7.",
        "groups": [
          [
            [
              3,
              "Key 7"
            ]
          ]
        ]
      },
      {
        "text": "West-lift terminals were physically disconnected.",
        "groups": [
          [
            [
              2,
              "West lift",
              true
            ]
          ]
        ]
      }
    ]
  },
  {
    "title": "The Glass Orchard",
    "brief": "A prototype seed was swapped with an inert copy. Match glove trace, greenhouse row, and transit log.",
    "culprit": "Niko Vale",
    "sus": [
      [
        "Niko Vale",
        "Silver gloves",
        "Row C",
        "Tram"
      ],
      [
        "Ember Sol",
        "Green gloves",
        "Row C",
        "Foot"
      ],
      [
        "Rhea Moss",
        "Silver gloves",
        "Row A",
        "Tram"
      ],
      [
        "Cal Ire",
        "Black gloves",
        "Row C",
        "Tram"
      ]
    ],
    "clues": [
      {
        "text": "Microscope fibers came from silver gloves.",
        "groups": [
          [
            [
              1,
              "Silver gloves"
            ]
          ]
        ]
      },
      {
        "text": "The exchange occurred in Row C.",
        "groups": [
          [
            [
              2,
              "Row C"
            ]
          ]
        ]
      },
      {
        "text": "The culprit arrived by tram.",
        "groups": [
          [
            [
              3,
              "Tram"
            ]
          ]
        ]
      },
      {
        "text": "Row A was under continuous camera coverage.",
        "groups": [
          [
            [
              2,
              "Row A",
              true
            ]
          ]
        ]
      }
    ]
  },
  {
    "title": "The Echo Ledger",
    "brief": "A ledger was altered between two audit pulses. Identify the only analyst matching terminal, cipher family, and access window.",
    "culprit": "Yara Quill",
    "sus": [
      [
        "Yara Quill",
        "Terminal 3",
        "Helix cipher",
        "Window B"
      ],
      [
        "Kade Rune",
        "Terminal 1",
        "Helix cipher",
        "Window B"
      ],
      [
        "Lio Crest",
        "Terminal 3",
        "Spiral cipher",
        "Window B"
      ],
      [
        "Fenn Oris",
        "Terminal 3",
        "Helix cipher",
        "Window A"
      ]
    ],
    "clues": [
      {
        "text": "The edit came from Terminal 3.",
        "groups": [
          [
            [
              1,
              "Terminal 3"
            ]
          ]
        ]
      },
      {
        "text": "The forged checksum used the Helix cipher.",
        "groups": [
          [
            [
              2,
              "Helix cipher"
            ]
          ]
        ]
      },
      {
        "text": "The access timestamp falls inside Window B.",
        "groups": [
          [
            [
              3,
              "Window B"
            ]
          ]
        ]
      },
      {
        "text": "Window A closed before the first audit pulse.",
        "groups": [
          [
            [
              3,
              "Window A",
              true
            ]
          ]
        ]
      }
    ]
  },
  {
    "title": "The Harbor Manifest",
    "brief": "A relief cargo was diverted at the harbor. Reconstruct the dispatcher's trail from separate records.",
    "culprit": "Ira Sable",
    "sus": [
      [
        "Dena Ash",
        "Blue pass",
        "Pier 4",
        "Ferry"
      ],
      [
        "Ira Sable",
        "Blue pass",
        "Pier 4",
        "Tram"
      ],
      [
        "Milo Ren",
        "Red pass",
        "Pier 4",
        "Tram"
      ],
      [
        "Nell Orin",
        "Blue pass",
        "Pier 2",
        "Tram"
      ],
      [
        "Venn Quay",
        "Green pass",
        "Pier 2",
        "Ferry"
      ]
    ],
    "clues": [
      {
        "text": "The dispatch used a blue pass.",
        "groups": [
          [
            [
              1,
              "Blue pass"
            ]
          ]
        ]
      },
      {
        "text": "The scanner at Pier 4 recorded the dispatch.",
        "groups": [
          [
            [
              2,
              "Pier 4"
            ]
          ]
        ]
      },
      {
        "text": "The dispatcher did not arrive by ferry.",
        "groups": [
          [
            [
              3,
              "Ferry",
              true
            ]
          ]
        ]
      },
      {
        "text": "The tram receipt confirms the journey.",
        "groups": [
          [
            [
              3,
              "Tram"
            ]
          ]
        ]
      }
    ]
  },
  {
    "title": "The False Forecast",
    "brief": "A weather station sent a counterfeit storm forecast. Compare the transmitter record with access and calibration.",
    "culprit": "Uma Finch",
    "sus": [
      [
        "Sio Lane",
        "Dawn",
        "Mast A",
        "Quartz"
      ],
      [
        "Lira Snow",
        "Dawn",
        "Mast B",
        "Copper"
      ],
      [
        "Uma Finch",
        "Dawn",
        "Mast A",
        "Copper"
      ],
      [
        "Bex Ion",
        "Dusk",
        "Mast A",
        "Copper"
      ],
      [
        "Cato Bell",
        "Dawn",
        "Mast C",
        "Quartz"
      ]
    ],
    "clues": [
      {
        "text": "The message was sent at dawn.",
        "groups": [
          [
            [
              1,
              "Dawn"
            ]
          ]
        ]
      },
      {
        "text": "Only Mast A or Mast B transmitted that morning.",
        "groups": [
          [
            [
              2,
              "Mast A"
            ]
          ],
          [
            [
              2,
              "Mast B"
            ]
          ]
        ]
      },
      {
        "text": "The counterfeit trace was copper calibrated.",
        "groups": [
          [
            [
              3,
              "Copper"
            ]
          ]
        ]
      },
      {
        "text": "Mast B sent the signed authentic forecast, not the counterfeit.",
        "groups": [
          [
            [
              2,
              "Mast B",
              true
            ]
          ]
        ]
      }
    ]
  },
  {
    "title": "The Broken Compass",
    "brief": "A navigation prototype was altered on a test vessel. Separate what is possible from what the records exclude.",
    "culprit": "Ari Tern",
    "sus": [
      [
        "Kira Moss",
        "Crew",
        "Deck 2",
        "Gold tool"
      ],
      [
        "Ari Tern",
        "Visitor",
        "Deck 2",
        "Steel tool"
      ],
      [
        "Seth Raine",
        "Visitor",
        "Deck 1",
        "Steel tool"
      ],
      [
        "Jo Vela",
        "Crew",
        "Deck 2",
        "Steel tool"
      ],
      [
        "Faye Nox",
        "Visitor",
        "Deck 2",
        "Gold tool"
      ]
    ],
    "clues": [
      {
        "text": "The prototype was opened on Deck 2.",
        "groups": [
          [
            [
              2,
              "Deck 2"
            ]
          ]
        ]
      },
      {
        "text": "No gold-tool marks appear on the lock.",
        "groups": [
          [
            [
              3,
              "Gold tool",
              true
            ]
          ]
        ]
      },
      {
        "text": "The visitor log contains the matching access stamp.",
        "groups": [
          [
            [
              1,
              "Visitor"
            ]
          ]
        ]
      },
      {
        "text": "A steel tool matches the remaining impression.",
        "groups": [
          [
            [
              3,
              "Steel tool"
            ]
          ]
        ]
      }
    ]
  },
  {
    "title": "The Midnight Mosaic",
    "brief": "Someone replaced an exhibit tile during a silent maintenance window. Two records narrow the search; a third is deliberately incomplete.",
    "culprit": "Rin Oriel",
    "sus": [
      [
        "Mara Flint",
        "North wing",
        "Silver tag",
        "Cart"
      ],
      [
        "Voss Reed",
        "North wing",
        "Silver tag",
        "Lift"
      ],
      [
        "Rin Oriel",
        "North wing",
        "Bronze tag",
        "Lift"
      ],
      [
        "Kian Bell",
        "South wing",
        "Bronze tag",
        "Lift"
      ],
      [
        "Ola Sorn",
        "North wing",
        "Bronze tag",
        "Cart"
      ]
    ],
    "clues": [
      {
        "text": "The North wing seal recorded the replacement.",
        "groups": [
          [
            [
              1,
              "North wing"
            ]
          ]
        ]
      },
      {
        "text": "The transport was either a lift or a cart.",
        "groups": [
          [
            [
              3,
              "Lift"
            ]
          ],
          [
            [
              3,
              "Cart"
            ]
          ]
        ]
      },
      {
        "text": "The replacement used the bronze-tag service kit.",
        "groups": [
          [
            [
              2,
              "Bronze tag"
            ]
          ]
        ]
      },
      {
        "text": "The cart was sealed throughout the window.",
        "groups": [
          [
            [
              3,
              "Cart",
              true
            ]
          ]
        ]
      }
    ]
  },
  {
    "title": "The Archive Switch",
    "brief": "A preservation command was redirected. Six technicians shared terminals and equipment; one conditional record pairs two traits.",
    "culprit": "Tala Merin",
    "sus": [
      [
        "Elin Vox",
        "Blue badge",
        "Vault 1",
        "Key Q"
      ],
      [
        "Noa Crest",
        "Blue badge",
        "Vault 2",
        "Key Q"
      ],
      [
        "Tala Merin",
        "Amber badge",
        "Vault 2",
        "Key R"
      ],
      [
        "Perr Ash",
        "Amber badge",
        "Vault 1",
        "Key R"
      ],
      [
        "Rae Kest",
        "Amber badge",
        "Vault 2",
        "Key Q"
      ],
      [
        "Luz Venn",
        "Cyan badge",
        "Vault 3",
        "Key R"
      ]
    ],
    "clues": [
      {
        "text": "The log excludes Vault 3.",
        "groups": [
          [
            [
              2,
              "Vault 3",
              true
            ]
          ]
        ]
      },
      {
        "text": "The signature pairs a blue badge with Key Q, or an amber badge with Key R.",
        "groups": [
          [
            [
              1,
              "Blue badge"
            ],
            [
              3,
              "Key Q"
            ]
          ],
          [
            [
              1,
              "Amber badge"
            ],
            [
              3,
              "Key R"
            ]
          ]
        ]
      },
      {
        "text": "Vault 2 issued the command.",
        "groups": [
          [
            [
              2,
              "Vault 2"
            ]
          ]
        ]
      },
      {
        "text": "The verifier recorded Key R, not Key Q.",
        "groups": [
          [
            [
              3,
              "Key R"
            ]
          ]
        ]
      }
    ]
  },
  {
    "title": "The Unsent Signal",
    "brief": "A emergency beacon was silently rerouted. Match the paired route record and eliminate the authenticated maintenance transmission.",
    "culprit": "Daro Wynn",
    "sus": [
      [
        "Ivo Neri",
        "Day",
        "Relay A",
        "Green channel"
      ],
      [
        "Eda Sol",
        "Night",
        "Relay B",
        "Amber channel"
      ],
      [
        "Daro Wynn",
        "Night",
        "Relay A",
        "Amber channel"
      ],
      [
        "Vela Quill",
        "Night",
        "Relay A",
        "Green channel"
      ],
      [
        "Cira Hale",
        "Day",
        "Relay B",
        "Amber channel"
      ],
      [
        "Nim Vale",
        "Night",
        "Relay C",
        "Amber channel"
      ]
    ],
    "clues": [
      {
        "text": "Relay C was offline.",
        "groups": [
          [
            [
              2,
              "Relay C",
              true
            ]
          ]
        ]
      },
      {
        "text": "The beacon used either Relay A on the night shift or Relay B on the day shift.",
        "groups": [
          [
            [
              1,
              "Night"
            ],
            [
              2,
              "Relay A"
            ]
          ],
          [
            [
              1,
              "Day"
            ],
            [
              2,
              "Relay B"
            ]
          ]
        ]
      },
      {
        "text": "The intercepted channel was amber.",
        "groups": [
          [
            [
              3,
              "Amber channel"
            ]
          ]
        ]
      },
      {
        "text": "The Relay B amber transmission was authenticated as maintenance.",
        "groups": [
          [
            [
              2,
              "Relay B",
              true
            ]
          ]
        ]
      }
    ]
  },
  {
    "title": "The Lantern Accord",
    "brief": "A council ballot seal was changed. Determine which witness matches both possible access pairings before reading the final timestamp.",
    "culprit": "Nera Kest",
    "sus": [
      [
        "Bram Aster",
        "East gate",
        "Bronze seal",
        "Window 1"
      ],
      [
        "Nera Kest",
        "West gate",
        "Silver seal",
        "Window 2"
      ],
      [
        "Yun Flint",
        "West gate",
        "Silver seal",
        "Window 1"
      ],
      [
        "Eli Moss",
        "East gate",
        "Bronze seal",
        "Window 2"
      ],
      [
        "Zia Reed",
        "West gate",
        "Bronze seal",
        "Window 2"
      ],
      [
        "Ori Voss",
        "North gate",
        "Silver seal",
        "Window 2"
      ]
    ],
    "clues": [
      {
        "text": "North gate was closed to all access.",
        "groups": [
          [
            [
              1,
              "North gate",
              true
            ]
          ]
        ]
      },
      {
        "text": "Access paired East gate with bronze, or West gate with silver.",
        "groups": [
          [
            [
              1,
              "East gate"
            ],
            [
              2,
              "Bronze seal"
            ]
          ],
          [
            [
              1,
              "West gate"
            ],
            [
              2,
              "Silver seal"
            ]
          ]
        ]
      },
      {
        "text": "The edit occurred in Window 2.",
        "groups": [
          [
            [
              3,
              "Window 2"
            ]
          ]
        ]
      },
      {
        "text": "The seal trace is not bronze.",
        "groups": [
          [
            [
              2,
              "Bronze seal",
              true
            ]
          ]
        ]
      }
    ]
  },
  {
    "title": "The Last Cipher",
    "brief": "The final audit combines paired tool logs with a contradiction in the transport record. No single clue is sufficient.",
    "culprit": "Kest Lumen",
    "sus": [
      [
        "Ira Flint",
        "Azure tag",
        "Vault B",
        "Lift"
      ],
      [
        "Sera Ash",
        "Copper tag",
        "Vault A",
        "Tram"
      ],
      [
        "Nox Reed",
        "Copper tag",
        "Vault A",
        "Lift"
      ],
      [
        "Kest Lumen",
        "Azure tag",
        "Vault B",
        "Tram"
      ],
      [
        "Oren Bell",
        "Azure tag",
        "Vault A",
        "Tram"
      ],
      [
        "Mira Sorn",
        "Copper tag",
        "Vault C",
        "Tram"
      ]
    ],
    "clues": [
      {
        "text": "Vault C was disconnected.",
        "groups": [
          [
            [
              2,
              "Vault C",
              true
            ]
          ]
        ]
      },
      {
        "text": "An Azure tag was logged at Vault B, or a Copper tag at Vault A.",
        "groups": [
          [
            [
              1,
              "Azure tag"
            ],
            [
              2,
              "Vault B"
            ]
          ],
          [
            [
              1,
              "Copper tag"
            ],
            [
              2,
              "Vault A"
            ]
          ]
        ]
      },
      {
        "text": "The matching transport ticket was for the tram.",
        "groups": [
          [
            [
              3,
              "Tram"
            ]
          ]
        ]
      },
      {
        "text": "The final packet bears an Azure tag.",
        "groups": [
          [
            [
              1,
              "Azure tag"
            ]
          ]
        ]
      }
    ]
  }
];
function matches(suspect,clue){return clue.groups.some(group=>group.every(([i,value,not])=>not?suspect[i]!==value:suspect[i]===value));}
function candidates(c,revealed){return c.sus.filter(s=>c.clues.slice(0,revealed).every(clue=>matches(s,clue)));}
function shuffled(list,random=Math.random){const copy=list.slice();for(let i=copy.length-1;i>0;i--){const j=Math.floor(random()*(i+1));[copy[i],copy[j]]=[copy[j],copy[i]];}return copy;}
function docket(mode,random=Math.random){return CASES.slice(0,mode==='extended'?CASES.length:4).map(c=>({...c,sus:shuffled(c.sus,random)}));}
root.CipherCourt=Object.freeze({CASES,docket,candidates});
})(typeof module==='object'&&module.exports?module.exports:window);
