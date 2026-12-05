### Input state: 
```
{'query': 'waterproof hiking boots under $200', 
'images': [], 
'mode': 'auto', 
'user_filters': Filters(category=None, color=None, waterproof=None, safety_toe=None, max_price=None, min_price=None), 
'top_k': 8, 
'variant': 'A', 
'trace': [], 
'usage': LLMUsage(calls=0, input_tokens=0, output_tokens=0, cost_usd=0.0, latency_ms=0.0, errors=[])
}
```

### API Docs
```
{
  "query": "waterproof hiking boots under $200",
  "image_base64": "string",
  "images_base64": [
    "string"
  ],
  "mode": "auto",
  "filters": {},
  "top_k": 8,
  "session_id": "string",
  "use_cache": true
}
```
```
curl -X 'POST' \
  'http://localhost:8000/search' \
  -H 'accept: */*' \
  -H 'Content-Type: application/json' \
  -d '{
  "query": "waterproof hiking boots under $200",
  "image_base64": "string",
  "images_base64": [
    "string"
  ],
  "mode": "auto",
  "filters": {},
  "top_k": 8,
  "session_id": "string",
  "use_cache": true
}'
```
### Response:

```
{
  "request_id": "7d54d3bf057b472d8ebc700b937a463b",
  "answer": "",
  "results": [
    {
      "boot": {
        "id": "BOOT-012",
        "name": "Granite Forge Switchback Pro",
        "brand": "Granite Forge",
        "category": "hiking",
        "color": "Tan",
        "material": "synthetic ripstop",
        "price": 189.99,
        "waterproof": true,
        "safety_toe": "none",
        "features": [
          "rock plate",
          "Vibram-style lug outsole",
          "breathable membrane",
          "waterproof lining"
        ],
        "description": "The Granite Forge Switchback Pro is a dependable hiking boot made from honey synthetic ripstop. Built for day hikes, it features rock plate, Vibram-style lug outsole, breathable membrane and waterproof lining. Fully waterproof to keep you dry. ",
        "reviews": [
          "A bit heavy, but very supportive and stable on uneven ground.",
          "Kept my feet dry through a full day of mountain trails."
        ],
        "images": [
          {
            "path": "images/BOOT-012/side_right.png",
            "view": "side_right"
          },
          {
            "path": "images/BOOT-012/side_left.png",
            "view": "side_left"
          },
          {
            "path": "images/BOOT-012/three_quarter.png",
            "view": "three_quarter"
          },
          {
            "path": "images/BOOT-012/front.png",
            "view": "front"
          },
          {
            "path": "images/BOOT-012/back.png",
            "view": "back"
          },
          {
            "path": "images/BOOT-012/top.png",
            "view": "top"
          },
          {
            "path": "images/BOOT-012/sole.png",
            "view": "sole"
          },
          {
            "path": "images/BOOT-012/detail_toe.png",
            "view": "detail_toe"
          },
          {
            "path": "images/BOOT-012/lifestyle.png",
            "view": "lifestyle"
          }
        ]
      },
      "score": 0.031009615384615385,
      "sources": [
        "keyword",
        "semantic"
      ],
      "evidence": "The Granite Forge Switchback Pro is a dependable hiking boot made from honey synthetic ripstop. Built for day hikes, it features rock plate, Vibram-style lug outsole, breathable membrane and waterproof lining. Fully waterproof to keep you dry.",
      "image_url": "/images/BOOT-012/side_right.png",
      "matched_view": null,
      "image_urls": [
        "/images/BOOT-012/side_right.png",
        "/images/BOOT-012/side_left.png",
        "/images/BOOT-012/three_quarter.png",
        "/images/BOOT-012/front.png",
        "/images/BOOT-012/back.png",
        "/images/BOOT-012/top.png",
        "/images/BOOT-012/sole.png",
        "/images/BOOT-012/detail_toe.png",
        "/images/BOOT-012/lifestyle.png"
      ]
    },
    {
      "boot": {
        "id": "BOOT-040",
        "name": "Lakeshore Marsh Classic",
        "brand": "Lakeshore",
        "category": "rain",
        "color": "black",
        "material": "natural rubber",
        "price": 129.99,
        "waterproof": true,
        "safety_toe": "none",
        "features": [
          "fully waterproof",
          "wide calf fit",
          "chemical-resistant"
        ],
        "description": "The Lakeshore Marsh Classic is a dependable rain boot made from brown natural rubber. Built for gardening, it features fully waterproof, wide calf fit and chemical-resistant. Fully waterproof to keep you dry. ",
        "reviews": [
          "A bit heavy, but very supportive and stable on uneven ground.",
          "Runs half a size large, order down. Quality of the natural rubber is excellent.",
          "Solid boot for the price, the sole has held up for a year."
        ],
        "images": [
          {
            "path": "images/BOOT-040/side_right.png",
            "view": "side_right"
          },
          {
            "path": "images/BOOT-040/side_left.png",
            "view": "side_left"
          },
          {
            "path": "images/BOOT-040/three_quarter.png",
            "view": "three_quarter"
          },
          {
            "path": "images/BOOT-040/front.png",
            "view": "front"
          },
          {
            "path": "images/BOOT-040/back.png",
            "view": "back"
          },
          {
            "path": "images/BOOT-040/top.png",
            "view": "top"
          },
          {
            "path": "images/BOOT-040/sole.png",
            "view": "sole"
          },
          {
            "path": "images/BOOT-040/detail_toe.png",
            "view": "detail_toe"
          },
          {
            "path": "images/BOOT-040/lifestyle.png",
            "view": "lifestyle"
          }
        ]
      },
      "score": 0.030621785881252923,
      "sources": [
        "keyword",
        "semantic"
      ],
      "evidence": "The Lakeshore Marsh Classic is a dependable rain boot made from brown natural rubber. Built for gardening, it features fully waterproof, wide calf fit and chemical-resistant. Fully waterproof to keep you dry.",
      "image_url": "/images/BOOT-040/side_right.png",
      "matched_view": null,
      "image_urls": [
        "/images/BOOT-040/side_right.png",
        "/images/BOOT-040/side_left.png",
        "/images/BOOT-040/three_quarter.png",
        "/images/BOOT-040/front.png",
        "/images/BOOT-040/back.png",
        "/images/BOOT-040/top.png",
        "/images/BOOT-040/sole.png",
        "/images/BOOT-040/detail_toe.png",
        "/images/BOOT-040/lifestyle.png"
      ]
    },
    {
      "boot": {
        "id": "BOOT-010",
        "name": "Ironpeak Summit",
        "brand": "Ironpeak",
        "category": "hiking",
        "color": "brown",
        "material": "synthetic ripstop",
        "price": 214.99,
        "waterproof": true,
        "safety_toe": "none",
        "features": [
          "lightweight EVA midsole",
          "breathable membrane",
          "speed-lace hooks",
          "waterproof lining"
        ],
        "description": "The Ironpeak Summit is a all-day hiking boot made from black synthetic ripstop. Built for mountain trails, it features lightweight EVA midsole, breathable membrane, speed-lace hooks and waterproof lining. Fully waterproof to keep you dry. ",
        "reviews": [
          "Solid boot for the price, the sole has held up for a year.",
          "Runs half a size large, order down. Quality of the synthetic ripstop is excellent."
        ],
        "images": [
          {
            "path": "images/BOOT-010/side_right.png",
            "view": "side_right"
          },
          {
            "path": "images/BOOT-010/side_left.png",
            "view": "side_left"
          },
          {
            "path": "images/BOOT-010/three_quarter.png",
            "view": "three_quarter"
          },
          {
            "path": "images/BOOT-010/front.png",
            "view": "front"
          },
          {
            "path": "images/BOOT-010/back.png",
            "view": "back"
          },
          {
            "path": "images/BOOT-010/top.png",
            "view": "top"
          },
          {
            "path": "images/BOOT-010/sole.png",
            "view": "sole"
          },
          {
            "path": "images/BOOT-010/detail_toe.png",
            "view": "detail_toe"
          },
          {
            "path": "images/BOOT-010/lifestyle.png",
            "view": "lifestyle"
          },
          {
            "path": "images/BOOT-010/detail_heel.png",
            "view": "detail_heel"
          }
        ]
      },
      "score": 0.03036576949620428,
      "sources": [
        "keyword",
        "semantic"
      ],
      "evidence": "Ironpeak Summit by Ironpeak (SKU BOOT-010). hiking boot. color brown. synthetic ripstop. waterproof. soft toe. price $214.99. features: lightweight EVA midsole, breathable membrane, speed-lace hooks, waterproof lining",
      "image_url": "/images/BOOT-010/side_right.png",
      "matched_view": null,
      "image_urls": [
        "/images/BOOT-010/side_right.png",
        "/images/BOOT-010/side_left.png",
        "/images/BOOT-010/three_quarter.png",
        "/images/BOOT-010/front.png",
        "/images/BOOT-010/back.png",
        "/images/BOOT-010/top.png",
        "/images/BOOT-010/sole.png",
        "/images/BOOT-010/detail_toe.png",
        "/images/BOOT-010/lifestyle.png",
        "/images/BOOT-010/detail_heel.png"
      ]
    },
    {
      "boot": {
        "id": "BOOT-014",
        "name": "Lakeshore Ridge Lite",
        "brand": "Lakeshore",
        "category": "hiking",
        "color": "brown",
        "material": "waterproof nubuck",
        "price": 119.99,
        "waterproof": false,
        "safety_toe": "none",
        "features": [
          "breathable membrane",
          "Vibram-style lug outsole",
          "lightweight EVA midsole"
        ],
        "description": "The Lakeshore Ridge Lite is a rugged hiking boot made from oxblood waterproof nubuck. Built for muddy forest paths, it features breathable membrane, Vibram-style lug outsole and lightweight EVA midsole. ",
        "reviews": [
          "Wore these for day hikes and my feet felt great after 10 hours.",
          "Wore these for mountain trails and my feet felt great after 10 hours.",
          "Looks even better in person, the oxblood color is rich and deep.",
          "Kept my feet dry through a full day of mountain trails."
        ],
        "images": [
          {
            "path": "images/BOOT-014/side_right.png",
            "view": "side_right"
          },
          {
            "path": "images/BOOT-014/side_left.png",
            "view": "side_left"
          },
          {
            "path": "images/BOOT-014/three_quarter.png",
            "view": "three_quarter"
          },
          {
            "path": "images/BOOT-014/front.png",
            "view": "front"
          },
          {
            "path": "images/BOOT-014/back.png",
            "view": "back"
          },
          {
            "path": "images/BOOT-014/top.png",
            "view": "top"
          },
          {
            "path": "images/BOOT-014/sole.png",
            "view": "sole"
          },
          {
            "path": "images/BOOT-014/detail_toe.png",
            "view": "detail_toe"
          },
          {
            "path": "images/BOOT-014/lifestyle.png",
            "view": "lifestyle"
          },
          {
            "path": "images/BOOT-014/detail_heel.png",
            "view": "detail_heel"
          }
        ]
      },
      "score": 0.030090497737556562,
      "sources": [
        "keyword",
        "semantic"
      ],
      "evidence": "The Lakeshore Ridge Lite is a rugged hiking boot made from oxblood waterproof nubuck. Built for muddy forest paths, it features breathable membrane, Vibram-style lug outsole and lightweight EVA midsole.",
      "image_url": "/images/BOOT-014/side_right.png",
      "matched_view": null,
      "image_urls": [
        "/images/BOOT-014/side_right.png",
        "/images/BOOT-014/side_left.png",
        "/images/BOOT-014/three_quarter.png",
        "/images/BOOT-014/front.png",
        "/images/BOOT-014/back.png",
        "/images/BOOT-014/top.png",
        "/images/BOOT-014/sole.png",
        "/images/BOOT-014/detail_toe.png",
        "/images/BOOT-014/lifestyle.png",
        "/images/BOOT-014/detail_heel.png"
      ]
    },
    {
      "boot": {
        "id": "BOOT-011",
        "name": "Ironpeak Summit",
        "brand": "Ironpeak",
        "category": "hiking",
        "color": "brown",
        "material": "synthetic ripstop",
        "price": 179.99,
        "waterproof": true,
        "safety_toe": "none",
        "features": [
          "lightweight EVA midsole",
          "speed-lace hooks",
          "padded collar",
          "waterproof lining"
        ],
        "description": "The Ironpeak Summit is a premium hiking boot made from tan synthetic ripstop. Built for muddy forest paths, it features lightweight EVA midsole, speed-lace hooks, padded collar and waterproof lining. Fully waterproof to keep you dry. ",
        "reviews": [
          "Kept my feet dry through a full day of muddy forest paths.",
          "Kept my feet dry through a full day of mountain trails.",
          "Looks even better in person, the tan color is rich and deep."
        ],
        "images": [
          {
            "path": "images/BOOT-011/side_right.png",
            "view": "side_right"
          },
          {
            "path": "images/BOOT-011/side_left.png",
            "view": "side_left"
          },
          {
            "path": "images/BOOT-011/three_quarter.png",
            "view": "three_quarter"
          },
          {
            "path": "images/BOOT-011/front.png",
            "view": "front"
          },
          {
            "path": "images/BOOT-011/back.png",
            "view": "back"
          },
          {
            "path": "images/BOOT-011/top.png",
            "view": "top"
          },
          {
            "path": "images/BOOT-011/sole.png",
            "view": "sole"
          },
          {
            "path": "images/BOOT-011/detail_toe.png",
            "view": "detail_toe"
          },
          {
            "path": "images/BOOT-011/detail_heel.png",
            "view": "detail_heel"
          }
        ]
      },
      "score": 0.02928692699490662,
      "sources": [
        "keyword",
        "semantic"
      ],
      "evidence": "The Ironpeak Summit is a premium hiking boot made from tan synthetic ripstop. Built for muddy forest paths, it features lightweight EVA midsole, speed-lace hooks, padded collar and waterproof lining. Fully waterproof to keep you dry.",
      "image_url": "/images/BOOT-011/side_right.png",
      "matched_view": null,
      "image_urls": [
        "/images/BOOT-011/side_right.png",
        "/images/BOOT-011/side_left.png",
        "/images/BOOT-011/three_quarter.png",
        "/images/BOOT-011/front.png",
        "/images/BOOT-011/back.png",
        "/images/BOOT-011/top.png",
        "/images/BOOT-011/sole.png",
        "/images/BOOT-011/detail_toe.png",
        "/images/BOOT-011/detail_heel.png"
      ]
    },
    {
      "boot": {
        "id": "BOOT-033",
        "name": "Timber Trail Marsh Pro",
        "brand": "Timber Trail",
        "category": "rain",
        "color": "honey",
        "material": "neoprene-lined rubber",
        "price": 134.99,
        "waterproof": true,
        "safety_toe": "none",
        "features": [
          "fully waterproof",
          "wide calf fit",
          "removable insole"
        ],
        "description": "The Timber Trail Marsh Pro is a versatile rain boot made from honey neoprene-lined rubber. Built for muddy festivals, it features fully waterproof, wide calf fit and removable insole. Fully waterproof to keep you dry. ",
        "reviews": [
          "Solid boot for the price, the sole has held up for a year.",
          "Solid boot for the price, the sole has held up for a year.",
          "Kept my feet dry through a full day of muddy festivals.",
          "A bit heavy, but very supportive and stable on uneven ground."
        ],
        "images": [
          {
            "path": "images/BOOT-033/side_right.png",
            "view": "side_right"
          },
          {
            "path": "images/BOOT-033/side_left.png",
            "view": "side_left"
          },
          {
            "path": "images/BOOT-033/three_quarter.png",
            "view": "three_quarter"
          },
          {
            "path": "images/BOOT-033/front.png",
            "view": "front"
          },
          {
            "path": "images/BOOT-033/back.png",
            "view": "back"
          },
          {
            "path": "images/BOOT-033/top.png",
            "view": "top"
          },
          {
            "path": "images/BOOT-033/sole.png",
            "view": "sole"
          },
          {
            "path": "images/BOOT-033/detail_toe.png",
            "view": "detail_toe"
          }
        ]
      },
      "score": 0.02921395544346364,
      "sources": [
        "keyword",
        "semantic"
      ],
      "evidence": "The Timber Trail Marsh Pro is a versatile rain boot made from honey neoprene-lined rubber. Built for muddy festivals, it features fully waterproof, wide calf fit and removable insole. Fully waterproof to keep you dry.",
      "image_url": "/images/BOOT-033/side_right.png",
      "matched_view": null,
      "image_urls": [
        "/images/BOOT-033/side_right.png",
        "/images/BOOT-033/side_left.png",
        "/images/BOOT-033/three_quarter.png",
        "/images/BOOT-033/front.png",
        "/images/BOOT-033/back.png",
        "/images/BOOT-033/top.png",
        "/images/BOOT-033/sole.png",
        "/images/BOOT-033/detail_toe.png"
      ]
    },
    {
      "boot": {
        "id": "BOOT-035",
        "name": "Ironpeak Marsh Classic",
        "brand": "Ironpeak",
        "category": "rain",
        "color": "olive",
        "material": "PVC",
        "price": 174.99,
        "waterproof": true,
        "safety_toe": "none",
        "features": [
          "chemical-resistant",
          "fully waterproof",
          "self-cleaning tread"
        ],
        "description": "The Ironpeak Marsh Classic is a heritage rain boot made from olive PVC. Built for rainy days, it features chemical-resistant, fully waterproof and self-cleaning tread. Fully waterproof to keep you dry. ",
        "reviews": [
          "Kept my feet dry through a full day of muddy festivals.",
          "Kept my feet dry through a full day of rainy days.",
          "Wore these for farm chores and my feet felt great after 10 hours.",
          "Took about two weeks to break in, now they are the most comfortable boots I own."
        ],
        "images": [
          {
            "path": "images/BOOT-035/side_right.png",
            "view": "side_right"
          },
          {
            "path": "images/BOOT-035/side_left.png",
            "view": "side_left"
          },
          {
            "path": "images/BOOT-035/three_quarter.png",
            "view": "three_quarter"
          },
          {
            "path": "images/BOOT-035/front.png",
            "view": "front"
          },
          {
            "path": "images/BOOT-035/back.png",
            "view": "back"
          },
          {
            "path": "images/BOOT-035/top.png",
            "view": "top"
          },
          {
            "path": "images/BOOT-035/sole.png",
            "view": "sole"
          },
          {
            "path": "images/BOOT-035/detail_toe.png",
            "view": "detail_toe"
          },
          {
            "path": "images/BOOT-035/detail_heel.png",
            "view": "detail_heel"
          }
        ]
      },
      "score": 0.028958333333333336,
      "sources": [
        "keyword",
        "semantic"
      ],
      "evidence": "The Ironpeak Marsh Classic is a heritage rain boot made from olive PVC. Built for rainy days, it features chemical-resistant, fully waterproof and self-cleaning tread. Fully waterproof to keep you dry.",
      "image_url": "/images/BOOT-035/side_right.png",
      "matched_view": null,
      "image_urls": [
        "/images/BOOT-035/side_right.png",
        "/images/BOOT-035/side_left.png",
        "/images/BOOT-035/three_quarter.png",
        "/images/BOOT-035/front.png",
        "/images/BOOT-035/back.png",
        "/images/BOOT-035/top.png",
        "/images/BOOT-035/sole.png",
        "/images/BOOT-035/detail_toe.png",
        "/images/BOOT-035/detail_heel.png"
      ]
    },
    {
      "boot": {
        "id": "BOOT-038",
        "name": "Lakeshore Monsoon II",
        "brand": "Lakeshore",
        "category": "rain",
        "color": "gray",
        "material": "neoprene-lined rubber",
        "price": 64.99,
        "waterproof": true,
        "safety_toe": "none",
        "features": [
          "fully waterproof",
          "removable insole",
          "wide calf fit"
        ],
        "description": "The Lakeshore Monsoon II is a dependable rain boot made from tan neoprene-lined rubber. Built for rainy days, it features fully waterproof, removable insole and wide calf fit. Fully waterproof to keep you dry. ",
        "reviews": [
          "A bit heavy, but very supportive and stable on uneven ground.",
          "Solid boot for the price, the sole has held up for a year."
        ],
        "images": [
          {
            "path": "images/BOOT-038/side_right.png",
            "view": "side_right"
          },
          {
            "path": "images/BOOT-038/side_left.png",
            "view": "side_left"
          },
          {
            "path": "images/BOOT-038/three_quarter.png",
            "view": "three_quarter"
          },
          {
            "path": "images/BOOT-038/front.png",
            "view": "front"
          },
          {
            "path": "images/BOOT-038/back.png",
            "view": "back"
          },
          {
            "path": "images/BOOT-038/top.png",
            "view": "top"
          },
          {
            "path": "images/BOOT-038/sole.png",
            "view": "sole"
          },
          {
            "path": "images/BOOT-038/detail_toe.png",
            "view": "detail_toe"
          },
          {
            "path": "images/BOOT-038/detail_heel.png",
            "view": "detail_heel"
          }
        ]
      },
      "score": 0.02886002886002886,
      "sources": [
        "keyword",
        "semantic"
      ],
      "evidence": "The Lakeshore Monsoon II is a dependable rain boot made from tan neoprene-lined rubber. Built for rainy days, it features fully waterproof, removable insole and wide calf fit. Fully waterproof to keep you dry.",
      "image_url": "/images/BOOT-038/side_right.png",
      "matched_view": null,
      "image_urls": [
        "/images/BOOT-038/side_right.png",
        "/images/BOOT-038/side_left.png",
        "/images/BOOT-038/three_quarter.png",
        "/images/BOOT-038/front.png",
        "/images/BOOT-038/back.png",
        "/images/BOOT-038/top.png",
        "/images/BOOT-038/sole.png",
        "/images/BOOT-038/detail_toe.png",
        "/images/BOOT-038/detail_heel.png"
      ]
    }
  ],
  "clarifying_question": null,
  "filters_applied": {},
  "relaxed_filters": [],
  "tools_used": [
    "keyword",
    "semantic"
  ],
  "understood_by": "rules",
  "grounded": true,
  "variant": "A",
  "latency_ms": 27.20789995510131,
  "cache_hit": false,
  "llm": {},
  "trace": []
}
```