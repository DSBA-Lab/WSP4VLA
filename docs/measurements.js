// Counts from WSP4VLA Tables 2–4 and 10, and the matched outcomes in Figure 3.
// B = both, C = clean only, P = perturbed only, N = neither.
const counts = {
  "transfer": [
    {
      "name": "Original policy",
      "pairs": "None",
      "changed": [
        572,
        960
      ],
      "clean": [
        205,
        240
      ]
    },
    {
      "name": "Copied update",
      "pairs": "Three source tasks",
      "changed": [
        557,
        960
      ],
      "clean": [
        193,
        240
      ]
    },
    {
      "name": "Angle-matched update",
      "pairs": "Another test task",
      "changed": [
        527,
        960
      ],
      "clean": [
        209,
        240
      ]
    },
    {
      "name": "Program on each task",
      "pairs": "Target task",
      "changed": [
        746,
        960
      ],
      "clean": [
        217,
        240
      ]
    },
    {
      "name": "Modified penalties",
      "pairs": "Target task",
      "changed": [
        755,
        960
      ],
      "clean": [
        213,
        240
      ]
    }
  ],
  "x": [
    {
      "name": "Original policy",
      "policies": 1,
      "changed": [
        8,
        64
      ],
      "clean": [
        62,
        64
      ]
    },
    {
      "name": "Task-specific",
      "policies": 32,
      "changed": [
        44,
        64
      ],
      "clean": [
        62,
        64
      ]
    },
    {
      "name": "Joint",
      "policies": 1,
      "changed": [
        50,
        64
      ],
      "clean": [
        63,
        64
      ]
    }
  ],
  "s": [
    {
      "name": "Original policy",
      "policies": 1,
      "changed": [
        20,
        96
      ],
      "clean": [
        31,
        48
      ]
    },
    {
      "name": "Task-specific",
      "policies": 32,
      "changed": [
        46,
        96
      ],
      "clean": [
        58,
        96
      ]
    },
    {
      "name": "Joint",
      "policies": 1,
      "changed": [
        29,
        96
      ],
      "clean": [
        30,
        48
      ]
    }
  ],
  "new": [
    {
      "name": "X-VLA · LIBERO-90",
      "change": "Blur",
      "changed": [
        0,
        21,
        32
      ],
      "clean": [
        32,
        32,
        32
      ],
      "interval": "[46.9,84.4]",
      "recovered": "21/32",
      "retained": "32/32"
    },
    {
      "name": "X-VLA · LIBERO-90",
      "change": "Shadow",
      "changed": [
        30,
        31,
        32
      ],
      "clean": [
        32,
        32,
        32
      ],
      "interval": "[-6.2,12.5]",
      "recovered": "2/2",
      "retained": "32/32"
    },
    {
      "name": "X-VLA · LIBERO-90",
      "change": "Translation",
      "changed": [
        13,
        15,
        32
      ],
      "clean": [
        32,
        32,
        32
      ],
      "interval": "[-6.2,18.8]",
      "recovered": "3/19",
      "retained": "32/32"
    },
    {
      "name": "SmolVLA · LIBERO-90",
      "change": "Blur",
      "changed": [
        5,
        10,
        32
      ],
      "clean": [
        11,
        10,
        32
      ],
      "interval": "[-3.1,37.5]",
      "recovered": "3/8",
      "retained": "8/11"
    },
    {
      "name": "SmolVLA · LIBERO-90",
      "change": "Shadow",
      "changed": [
        7,
        9,
        32
      ],
      "clean": [
        11,
        9,
        32
      ],
      "interval": "[-6.2,18.8]",
      "recovered": "1/4",
      "retained": "8/11"
    },
    {
      "name": "SmolVLA · LIBERO-90",
      "change": "Translation",
      "changed": [
        14,
        8,
        32
      ],
      "clean": [
        11,
        11,
        32
      ],
      "interval": "[-34.4,-3.1]",
      "recovered": "0/4",
      "retained": "10/11"
    },
    {
      "name": "SmolVLA · Meta-World",
      "change": "Shadow",
      "changed": [
        8,
        14,
        52
      ],
      "clean": [
        24,
        24,
        52
      ],
      "interval": "[-1.9,25.0]",
      "recovered": "6/18",
      "retained": "18/24"
    },
    {
      "name": "SmolVLA · Meta-World",
      "change": "Occlusion",
      "changed": [
        9,
        15,
        52
      ],
      "clean": [
        24,
        21,
        52
      ],
      "interval": "[-1.9,26.9]",
      "recovered": "8/18",
      "retained": "19/24"
    }
  ],
  "paired": {
    "translation": [
      [
        "Original policy",
        "CCCCBBBBCCBBCCBCBCCCCCBBBBBCCCCC"
      ],
      [
        "Protected edit",
        "CCCCBBBBCCBBCCBCBBBCCCCBBBBCCCCB"
      ],
      [
        "Edit without protection",
        "PBNBBPPPNCBBBPPPPPPPBPPPBPPPPPPB"
      ],
      [
        "Image correction",
        "BBBBPPPPNNPPBPPPPPPPPPPBPPPPPPPP"
      ]
    ],
    "blur": [
      [
        "Original policy",
        "CCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCC"
      ],
      [
        "Protected edit",
        "BCBBBBBBCCBBCCCBCBCBBCBBCCBBBBBB"
      ],
      [
        "Edit without protection",
        "BCCCNBBBCCBBCCCBBBCBPBBCNCBPBBBC"
      ],
      [
        "Image correction",
        "CCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCC"
      ]
    ]
  }
};
