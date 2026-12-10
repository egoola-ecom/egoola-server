"""The Seller Guide content — bilingual (English + Bangla), step-by-step
explanations of how each seller feature works. Written in plain, simple
language for sellers who may not be well educated, not translated from the
long-form technical docs/*.md guides (those are for admins/developers).

The facts here (every status name, every rule) are taken directly from the
Django code that enforces them (apps.catalog, apps.bidding, apps.orders,
apps.commission, apps.accounts, apps.engagement) — not paraphrased from the
admin docs — so a seller reading this gets the real rules, just in plain
words instead of code.

Every piece of text is stored as an `_en`/`_bn` pair so each client can show
either language from one response, picked by the seller's own toggle — see
GUIDE_LANG in the clients. This mirrors the existing `title`/`title_bn`
bilingual-field convention already used on listings/gigs, just applied to
guide content instead of catalog content.

Block types (same shape in every topic, rendered differently by each
client):
  steps  -> {title_en, title_bn, steps_en: [...], steps_bn: [...]}
  points -> {title_en, title_bn, items_en: [...], items_bn: [...]}
  words  -> {title_en, title_bn,
             items_en: [{term, means}], items_bn: [{term, means}]}
  faq    -> {items_en: [{q, a}], items_bn: [{q, a}]}
  note   -> {tone: "info"|"warn", text_en, text_bn}

A guide's own `icon` reuses the same icon-name keys Seller Web's nav already
uses for that feature (dashboard/listing/jobs/orders/wallet/profile/reviews)
so a client can show one consistent glyph for the feature and its guide.

NOTE: the Bangla text below is my own best-effort plain translation, not a
professionally reviewed one — worth a skim by a Bangla-speaking teammate
before this is relied on by real sellers.
"""

GUIDES: list[dict] = [
    {
        "slug": "dashboard",
        "icon": "dashboard",
        "order": 10,
        "title_en": "Dashboard",
        "title_bn": "ড্যাশবোর্ড",
        "summary_en": "Your home page, your account status, and what each status means.",
        "summary_bn": "আপনার হোম পেজ, আপনার অ্যাকাউন্টের অবস্থা, এবং প্রতিটি অবস্থার মানে।",
        "sections": [
            {
                "id": "what",
                "title_en": "What the Dashboard is for",
                "title_bn": "ড্যাশবোর্ড কীসের জন্য",
                "intro_en": "The Dashboard is the first page you see after you log in. It shows your account status and reminds you what to do next.",
                "intro_bn": "লগইন করার পর আপনি প্রথমে এই পেজটিই দেখবেন। এখানে আপনার অ্যাকাউন্টের অবস্থা এবং পরবর্তী করণীয় দেখানো হয়।",
                "blocks": [
                    {
                        "type": "steps",
                        "title_en": "How to open it",
                        "title_bn": "কীভাবে খুলবেন",
                        "steps_en": [
                            "Log in to the Seller App or Seller Web.",
                            "You will land on Dashboard automatically.",
                            "You can also tap \"Dashboard\" in the menu any time.",
                        ],
                        "steps_bn": [
                            "সেলার অ্যাপ বা সেলার ওয়েবে লগইন করুন।",
                            "লগইন করার পর আপনি সরাসরি ড্যাশবোর্ডে চলে আসবেন।",
                            "যেকোনো সময় মেনু থেকে \"ড্যাশবোর্ড\" চাপলেও এখানে আসতে পারবেন।",
                        ],
                    },
                ],
            },
            {
                "id": "status",
                "title_en": "Your two account switches",
                "title_bn": "আপনার অ্যাকাউন্টের দুটি সুইচ",
                "intro_en": "Egoola checks two separate things about your account: whether your documents were approved (\"Verification\"), and whether your account is currently switched on (\"Status\"). Both must be good for you to sell.",
                "intro_bn": "Egoola আপনার অ্যাকাউন্টের দুটি আলাদা জিনিস দেখে: আপনার কাগজপত্র অনুমোদিত হয়েছে কিনা (\"ভেরিফিকেশন\"), এবং আপনার অ্যাকাউন্ট এখন চালু আছে কিনা (\"স্ট্যাটাস\")। বিক্রি করতে হলে দুটোই ঠিক থাকতে হবে।",
                "blocks": [
                    {
                        "type": "words",
                        "title_en": "Verification status (your documents)",
                        "title_bn": "ভেরিফিকেশন স্ট্যাটাস (আপনার কাগজপত্র)",
                        "items_en": [
                            {"term": "Unverified", "means": "You haven't submitted your documents for checking yet."},
                            {"term": "Pending", "means": "Your documents are submitted and waiting for an admin to check them."},
                            {"term": "Verified", "means": "An admin approved your documents. This never changes back on its own."},
                            {"term": "Rejected", "means": "An admin found a problem with your documents. Fix them and resubmit."},
                        ],
                        "items_bn": [
                            {"term": "আনভেরিফাইড", "means": "আপনি এখনো যাচাইয়ের জন্য কাগজপত্র জমা দেননি।"},
                            {"term": "পেন্ডিং", "means": "কাগজপত্র জমা দেওয়া হয়েছে, অ্যাডমিনের যাচাইয়ের অপেক্ষায়।"},
                            {"term": "ভেরিফাইড", "means": "অ্যাডমিন আপনার কাগজপত্র অনুমোদন করেছেন। এটি নিজে থেকে আর পরিবর্তন হয় না।"},
                            {"term": "রিজেক্টেড", "means": "অ্যাডমিন আপনার কাগজপত্রে সমস্যা পেয়েছেন। ঠিক করে আবার জমা দিন।"},
                        ],
                    },
                    {
                        "type": "words",
                        "title_en": "Status (your switch)",
                        "title_bn": "স্ট্যাটাস (আপনার সুইচ)",
                        "items_en": [
                            {"term": "Active", "means": "Your account is fully on."},
                            {"term": "Inactive", "means": "A new seller starts here. You can still log in and edit your profile while you wait."},
                            {"term": "Suspended", "means": "An admin has locked your account. You can look, but not change anything — contact support."},
                        ],
                        "items_bn": [
                            {"term": "অ্যাক্টিভ", "means": "আপনার অ্যাকাউন্ট সম্পূর্ণভাবে চালু আছে।"},
                            {"term": "ইনঅ্যাক্টিভ", "means": "একজন নতুন বিক্রেতা এখান থেকেই শুরু করেন। অপেক্ষার সময় লগইন করে প্রোফাইল পরিবর্তন করা যায়।"},
                            {"term": "সাসপেন্ডেড", "means": "অ্যাডমিন আপনার অ্যাকাউন্ট বন্ধ করে দিয়েছেন। আপনি দেখতে পারবেন, পরিবর্তন করতে পারবেন না — সাপোর্টে যোগাযোগ করুন।"},
                        ],
                    },
                    {
                        "type": "points",
                        "title_en": "What you can do, for each combination",
                        "title_bn": "কোন অবস্থায় আপনি কী করতে পারেন",
                        "items_en": [
                            "Verified + Active: you can do everything — sell, bid, see orders and wallet.",
                            "Anything else that isn't Suspended, and isn't (Verified + not Active): you can still edit your profile and documents while you wait.",
                            "Suspended, or (Verified but not Active — an admin paused an already-approved account): you are locked. You can look, but change nothing. Contact support.",
                            "Rejected is a special case: even though it often comes with Suspended, you are still allowed to fix your documents and resubmit.",
                        ],
                        "items_bn": [
                            "ভেরিফাইড + অ্যাক্টিভ: আপনি সব কিছু করতে পারবেন — বিক্রি, বিড, অর্ডার ও ওয়ালেট দেখা।",
                            "সাসপেন্ডেড নয় এবং (ভেরিফাইড কিন্তু অ্যাক্টিভ নয়) নয় — এমন বাকি সব অবস্থায়: অপেক্ষার সময় প্রোফাইল ও কাগজপত্র পরিবর্তন করতে পারবেন।",
                            "সাসপেন্ডেড, অথবা (ভেরিফাইড কিন্তু অ্যাক্টিভ নয় — অ্যাডমিন একটি অনুমোদিত অ্যাকাউন্ট থামিয়ে দিয়েছেন): আপনি লক অবস্থায় আছেন। শুধু দেখতে পারবেন, পরিবর্তন করতে পারবেন না — সাপোর্টে যোগাযোগ করুন।",
                            "রিজেক্টেড একটি বিশেষ অবস্থা: এটি প্রায়ই সাসপেন্ডেডের সাথে থাকে, তবুও আপনি কাগজপত্র ঠিক করে আবার জমা দিতে পারবেন।",
                        ],
                    },
                ],
            },
        ],
    },
    {
        "slug": "listing",
        "icon": "listing",
        "order": 20,
        "title_en": "Listing (Product & Gig)",
        "title_bn": "লিস্টিং (পণ্য ও গিগ)",
        "summary_en": "Full rules for adding a product or a gig: what's required, every status, and what happens when you edit one.",
        "summary_bn": "পণ্য বা গিগ যোগ করার সম্পূর্ণ নিয়ম: কী কী লাগবে, প্রতিটি স্ট্যাটাস, এবং পরিবর্তন করলে কী হয়।",
        "sections": [
            {
                "id": "status",
                "title_en": "Every listing status",
                "title_bn": "লিস্টিংয়ের প্রতিটি স্ট্যাটাস",
                "intro_en": "A Product and a Gig use the exact same statuses and the exact same rules — only the fields you fill in differ (see below).",
                "intro_bn": "পণ্য ও গিগ দুটোই একই স্ট্যাটাস এবং একই নিয়ম মেনে চলে — শুধু কোন ঘরগুলো পূরণ করবেন তা ভিন্ন (নিচে দেখুন)।",
                "blocks": [
                    {
                        "type": "words",
                        "title_en": "Words you will see",
                        "title_bn": "যেসব শব্দ দেখবেন",
                        "items_en": [
                            {"term": "Draft", "means": "Saved but not sent for checking yet."},
                            {"term": "Pending", "means": "Waiting for an admin to check it."},
                            {"term": "Approved", "means": "Live. Buyers can see and order it."},
                            {"term": "Rejected", "means": "An admin did not approve it. Fix it and it goes back to Pending."},
                            {"term": "Changes requested", "means": "An admin wants something fixed before it can go live. Fix it and it goes back to Pending."},
                        ],
                        "items_bn": [
                            {"term": "ড্রাফট", "means": "সংরক্ষিত কিন্তু এখনো যাচাইয়ের জন্য পাঠানো হয়নি।"},
                            {"term": "পেন্ডিং", "means": "অ্যাডমিনের যাচাইয়ের অপেক্ষায় আছে।"},
                            {"term": "অনুমোদিত", "means": "লাইভ। ক্রেতারা দেখে অর্ডার করতে পারবে।"},
                            {"term": "রিজেক্টেড", "means": "অ্যাডমিন অনুমোদন দেননি। ঠিক করলে এটি আবার পেন্ডিং-এ চলে যাবে।"},
                            {"term": "পরিবর্তন চাওয়া হয়েছে", "means": "লাইভ হওয়ার আগে অ্যাডমিন কিছু ঠিক করতে বলেছেন। ঠিক করলে আবার পেন্ডিং-এ যাবে।"},
                        ],
                    },
                    {
                        "type": "note",
                        "tone": "info",
                        "text_en": "Important: if your listing is already Approved and you edit it, it stays Approved and the change shows immediately — it does NOT go back to Pending. Only a Rejected, Changes-requested, or Draft listing goes back to Pending when you save it again.",
                        "text_bn": "জরুরি: আপনার লিস্টিং যদি ইতিমধ্যে অনুমোদিত থাকে এবং আপনি সেটি পরিবর্তন করেন, তাহলে সেটি অনুমোদিতই থাকবে এবং পরিবর্তন সাথে সাথে দেখা যাবে — এটি আবার পেন্ডিং-এ যাবে না। শুধু রিজেক্টেড, পরিবর্তন চাওয়া হয়েছে, অথবা ড্রাফট অবস্থার লিস্টিং আবার সংরক্ষণ করলে পেন্ডিং-এ যায়।",
                    },
                    {
                        "type": "points",
                        "title_en": "What you can see about a listing's history",
                        "title_bn": "একটি লিস্টিংয়ের ইতিহাস সম্পর্কে আপনি কী দেখতে পারেন",
                        "items_en": [
                            "You can see your listing's status history (every status it has moved through) and the current reason if it's Rejected or Changes-requested.",
                            "You cannot see a full field-by-field change log of every edit ever made — that detailed log is for admins only.",
                        ],
                        "items_bn": [
                            "আপনি আপনার লিস্টিংয়ের স্ট্যাটাস ইতিহাস (এটি যেসব স্ট্যাটাসের মধ্য দিয়ে গেছে) এবং রিজেক্টেড বা পরিবর্তন চাওয়া হলে তার বর্তমান কারণ দেখতে পারবেন।",
                            "প্রতিটি পরিবর্তনের পূর্ণাঙ্গ ঘর-ভিত্তিক লগ আপনি দেখতে পারবেন না — সেই বিস্তারিত লগ শুধু অ্যাডমিনের জন্য।",
                        ],
                    },
                ],
            },
            {
                "id": "product",
                "title_en": "Adding a Product",
                "title_bn": "পণ্য যোগ করা",
                "intro_en": "A Product is a physical item you ship to the buyer (clothes, electronics, etc.).",
                "intro_bn": "পণ্য হলো এমন জিনিস যা আপনি ক্রেতাকে পাঠিয়ে দেন (পোশাক, ইলেকট্রনিক্স ইত্যাদি)।",
                "blocks": [
                    {
                        "type": "steps",
                        "title_en": "How to add a product",
                        "title_bn": "পণ্য যোগ করার ধাপ",
                        "steps_en": [
                            "Open \"Listing\" > \"Product\" from the menu.",
                            "Tap \"Add Product\".",
                            "Write a clear title and a full description.",
                            "Pick a category that matches your product — it must be an active product category.",
                            "Set a price (required — a product needs at least one price before you can submit it).",
                            "Save it — then add photos as a separate step: one thumbnail photo, plus up to 20 gallery photos/videos in total. You can come back and change or add more photos any time later.",
                            "Submit it for review.",
                        ],
                        "steps_bn": [
                            "মেনু থেকে \"লিস্টিং\" > \"পণ্য\" খুলুন।",
                            "\"পণ্য যোগ করুন\" চাপুন।",
                            "স্পষ্ট শিরোনাম ও পূর্ণ বিবরণ লিখুন।",
                            "আপনার পণ্যের সাথে মিলে এমন ক্যাটাগরি বেছে নিন — এটি অবশ্যই একটি সক্রিয় পণ্য ক্যাটাগরি হতে হবে।",
                            "দাম লিখুন (আবশ্যক — জমা দেওয়ার আগে পণ্যের অন্তত একটি দাম থাকতে হবে)।",
                            "সংরক্ষণ করুন — তারপর আলাদা ধাপে ছবি যোগ করুন: একটি থাম্বনেইল ছবি, এবং সব মিলিয়ে সর্বোচ্চ ২০টি গ্যালারি ছবি/ভিডিও। পরে যেকোনো সময় ফিরে এসে ছবি পরিবর্তন বা আরও যোগ করতে পারবেন।",
                            "যাচাইয়ের জন্য জমা দিন।",
                        ],
                    },
                    {
                        "type": "points",
                        "title_en": "Extra details that matter for a product",
                        "title_bn": "পণ্যের জন্য গুরুত্বপূর্ণ অতিরিক্ত তথ্য",
                        "items_en": [
                            "Stock quantity (how many you have) applies to products only, not gigs.",
                            "Listing type can be General, Used, Village, Retail, Wholesale, or Brand. Only \"Brand\" requires you to also pick a brand (and it must be an active brand) — the other types don't need one.",
                            "Variants (size, colour, etc.) are optional, but if you use them, every variant needs its own price, and all variants of one product must use the same set of attributes (e.g. all have a \"Size\", not some with \"Size\" and some without).",
                            "A discounted price must be lower than the regular price, and a discount's end date must be after its start date.",
                            "Your product's title must be different from your other products/gigs of the same kind — Egoola checks this automatically.",
                            "You never truly delete a SKU/variant once buyers may have ordered it — you turn it off instead (it stops showing to buyers, but past orders still show it correctly).",
                            "Country, State, City, and Thana (area) are optional on your product's place details, but if you fill them in, they must nest correctly — the state must belong to the country you picked, the city to that state, and so on.",
                            "If an admin later deactivates a brand, it does not break or hide your existing listings that already used it — it only stops new listings from picking it.",
                        ],
                        "items_bn": [
                            "স্টক পরিমাণ (আপনার কাছে কতগুলো আছে) শুধু পণ্যের জন্য, গিগের জন্য নয়।",
                            "লিস্টিং টাইপ হতে পারে General, Used, Village, Retail, Wholesale, অথবা Brand। শুধু \"Brand\" বেছে নিলে একটি ব্র্যান্ডও বেছে নিতে হবে (এবং সেটি অবশ্যই সক্রিয় হতে হবে) — বাকি ধরনগুলোতে ব্র্যান্ড লাগে না।",
                            "ভ্যারিয়েন্ট (সাইজ, রঙ ইত্যাদি) ঐচ্ছিক, তবে ব্যবহার করলে প্রতিটি ভ্যারিয়েন্টের নিজস্ব দাম থাকতে হবে, এবং একই পণ্যের সব ভ্যারিয়েন্টে একই ধরনের বৈশিষ্ট্য থাকতে হবে (যেমন সবগুলোতে \"সাইজ\" থাকবে, কিছুতে থাকবে কিছুতে থাকবে না — এটা চলবে না)।",
                            "ছাড়ের দাম অবশ্যই নিয়মিত দামের চেয়ে কম হতে হবে, এবং ছাড়ের শেষ তারিখ শুরুর তারিখের পরে হতে হবে।",
                            "আপনার পণ্যের শিরোনাম আপনার অন্য একই ধরনের পণ্য/গিগ থেকে ভিন্ন হতে হবে — Egoola এটি নিজে থেকেই পরীক্ষা করে।",
                            "ক্রেতারা হয়তো অর্ডার করে ফেলেছেন এমন একটি SKU/ভ্যারিয়েন্ট আপনি সত্যিকার অর্থে কখনো মুছতে পারবেন না — এর বদলে এটি বন্ধ (টার্ন অফ) করেন (এটি ক্রেতাদের কাছে আর দেখাবে না, কিন্তু আগের অর্ডারে এটি ঠিকভাবেই দেখাবে)।",
                            "দেশ, বিভাগ, শহর, ও থানা (এলাকা) আপনার পণ্যের স্থান-তথ্যে ঐচ্ছিক, কিন্তু পূরণ করলে এগুলো সঠিকভাবে সাজানো থাকতে হবে — বিভাগ অবশ্যই আপনার বেছে নেওয়া দেশের অন্তর্গত হতে হবে, শহর সেই বিভাগের অন্তর্গত, ইত্যাদি।",
                            "অ্যাডমিন পরে কোনো ব্র্যান্ড নিষ্ক্রিয় করলে, তা আপনার আগের লিস্টিং ভাঙে না বা লুকায় না — এটি শুধু নতুন লিস্টিংয়ে সেই ব্র্যান্ড বেছে নেওয়া বন্ধ করে দেয়।",
                        ],
                    },
                    {
                        "type": "note",
                        "tone": "warn",
                        "text_en": "Photo rules: thumbnail up to 10 MB (jpg/png/webp, exactly one). Gallery files up to 10 MB each, up to 10 files per upload, up to 20 files total per listing (jpg/png/webp/gif/mp4/pdf allowed). Use clear, real photos — this helps it get approved faster.",
                        "text_bn": "ছবির নিয়ম: থাম্বনেইল সর্বোচ্চ ১০ এমবি (jpg/png/webp, একটিমাত্র)। গ্যালারির প্রতিটি ফাইল সর্বোচ্চ ১০ এমবি, একবারে সর্বোচ্চ ১০টি ফাইল, এবং প্রতিটি লিস্টিংয়ে মোট সর্বোচ্চ ২০টি ফাইল (jpg/png/webp/gif/mp4/pdf চলবে)। স্পষ্ট ও আসল ছবি দিলে দ্রুত অনুমোদন পাওয়া যায়।",
                    },
                ],
            },
            {
                "id": "product-fields",
                "title_en": "Every Product field, explained",
                "title_bn": "পণ্যের প্রতিটি ঘর, ব্যাখ্যাসহ",
                "intro_en": "Here is exactly what every box on the Add Product form means.",
                "intro_bn": "পণ্য যোগ করার ফর্মের প্রতিটি ঘরের অর্থ এখানে ব্যাখ্যা করা হলো।",
                "blocks": [
                    {
                        "type": "words",
                        "title_en": "Form fields",
                        "title_bn": "ফর্মের ঘরগুলো",
                        "items_en": [
                            {"term": "Title", "means": "The product's name. Buyers see this everywhere, so make it clear and specific — e.g. \"Red Cotton Panjabi, Size L\" rather than just \"Panjabi\". It must be required, and different from your other products/gigs of the same kind."},
                            {"term": "Description", "means": "Required. The full details — what it is, what it's made of, how to use it, and anything else a buyer needs before buying."},
                            {"term": "Category", "means": "Required. Must be one of the Product categories (not a Gig/Job category), and it must currently be active — an inactive category cannot be chosen for a new listing."},
                            {"term": "Listing type", "means": "One of General, Used, Village, Retail, Wholesale, or Brand — pick whichever best describes your product. Only \"Brand\" means you must also pick a Brand; the rest don't need one."},
                            {"term": "Brand", "means": "Only required if Listing type is Brand. You pick from existing, active brands — you cannot type a brand new name freely."},
                            {"term": "Model", "means": "Optional. A model name or number, e.g. \"iPhone 13\"."},
                            {"term": "Origin", "means": "Optional. Where the product is made or sourced from."},
                            {"term": "Warranty", "means": "Optional. Any warranty you offer with it."},
                            {"term": "Measurement", "means": "Optional. Size, weight, or dimension details."},
                            {"term": "Minimum order quantity", "means": "The smallest amount a buyer must order in one go. Must be 1 or more — it cannot be 0."},
                            {"term": "Condition note", "means": "Optional. Useful for a used item, e.g. \"Used, like new\"."},
                            {"term": "Variants / Attributes", "means": "Optional. Use this only if your product comes in different versions like Size or Colour — see \"What is a SKU\" below to understand how this works."},
                            {"term": "Thumbnail photo", "means": "The one main photo buyers see first in search results — required, exactly one."},
                            {"term": "Gallery photos/videos", "means": "Optional extra photos or a short video showing the product from different angles or in use."},
                        ],
                        "items_bn": [
                            {"term": "টাইটেল (শিরোনাম)", "means": "পণ্যের নাম। ক্রেতারা সবখানে এটি দেখেন, তাই স্পষ্ট ও নির্দিষ্ট করে লিখুন — যেমন শুধু \"পাঞ্জাবি\" না লিখে \"লাল সুতি পাঞ্জাবি, সাইজ এল\" লিখুন। এটি আবশ্যক, এবং আপনার একই ধরনের অন্য পণ্য/গিগ থেকে ভিন্ন হতে হবে।"},
                            {"term": "বিবরণ", "means": "আবশ্যক। সম্পূর্ণ তথ্য — এটি কী, কী দিয়ে তৈরি, কীভাবে ব্যবহার করতে হয়, এবং কেনার আগে ক্রেতার যা জানা দরকার।"},
                            {"term": "ক্যাটাগরি", "means": "আবশ্যক। অবশ্যই পণ্য ক্যাটাগরি হতে হবে (গিগ/জব ক্যাটাগরি নয়), এবং এটি বর্তমানে সক্রিয় থাকতে হবে — নিষ্ক্রিয় ক্যাটাগরি নতুন লিস্টিংয়ের জন্য বেছে নেওয়া যাবে না।"},
                            {"term": "লিস্টিং টাইপ", "means": "General, Used, Village, Retail, Wholesale, অথবা Brand — আপনার পণ্যের সাথে যেটি সবচেয়ে বেশি মিলে সেটি বেছে নিন। শুধু \"Brand\" বেছে নিলে একটি ব্র্যান্ডও বেছে নিতে হবে; বাকিগুলোতে লাগে না।"},
                            {"term": "ব্র্যান্ড", "means": "শুধু লিস্টিং টাইপ Brand হলে আবশ্যক। বিদ্যমান, সক্রিয় ব্র্যান্ড থেকে বেছে নিতে হবে — নিজে নতুন ব্র্যান্ডের নাম লেখা যাবে না।"},
                            {"term": "মডেল", "means": "ঐচ্ছিক। মডেলের নাম বা নম্বর, যেমন \"আইফোন ১৩\"।"},
                            {"term": "উৎপত্তিস্থল", "means": "ঐচ্ছিক। পণ্যটি কোথায় তৈরি বা সংগৃহীত।"},
                            {"term": "ওয়ারেন্টি", "means": "ঐচ্ছিক। থাকলে ওয়ারেন্টির শর্তাবলি।"},
                            {"term": "পরিমাপ", "means": "ঐচ্ছিক। সাইজ, ওজন, বা মাপের তথ্য।"},
                            {"term": "সর্বনিম্ন অর্ডার পরিমাণ", "means": "একবারে ক্রেতাকে অবশ্যই যে পরিমাণ অর্ডার করতে হবে তার সর্বনিম্ন সংখ্যা। ১ বা তার বেশি হতে হবে — ০ হতে পারবে না।"},
                            {"term": "কন্ডিশন নোট", "means": "ঐচ্ছিক। পুরনো জিনিসের জন্য দরকারি, যেমন \"ব্যবহৃত, নতুনের মতো\"।"},
                            {"term": "ভ্যারিয়েন্ট / অ্যাট্রিবিউট", "means": "ঐচ্ছিক। আপনার পণ্য সাইজ বা রঙের মতো ভিন্ন সংস্করণে থাকলেই শুধু এটি ব্যবহার করুন — এটি কীভাবে কাজ করে তা বুঝতে নিচের \"SKU কী\" অংশ দেখুন।"},
                            {"term": "থাম্বনেইল ছবি", "means": "অনুসন্ধানে ক্রেতারা প্রথমে যে ছবিটি দেখেন — আবশ্যক, একটিমাত্র।"},
                            {"term": "গ্যালারি ছবি/ভিডিও", "means": "ঐচ্ছিক অতিরিক্ত ছবি বা ছোট ভিডিও, পণ্যটি বিভিন্ন কোণ থেকে বা ব্যবহারের সময় দেখানোর জন্য।"},
                        ],
                    },
                ],
            },
            {
                "id": "sku",
                "title_en": "What is a SKU, and why does it matter",
                "title_bn": "SKU কী, এবং এটি কেন গুরুত্বপূর্ণ",
                "intro_en": "SKU stands for \"Stock Keeping Unit\". In simple words, it just means one exact, sellable version of your product or gig — the thing that actually has a price.",
                "intro_bn": "SKU মানে \"স্টক কিপিং ইউনিট\"। সহজ কথায়, এটি আপনার পণ্য বা গিগের একটি নির্দিষ্ট, বিক্রয়যোগ্য সংস্করণ — যার আসলে একটি দাম আছে।",
                "blocks": [
                    {
                        "type": "points",
                        "title_en": "Why SKUs exist",
                        "title_bn": "SKU কেন দরকার",
                        "items_en": [
                            "Every product or gig needs at least one SKU before you can submit it — without one, it has no price, and nothing without a price can be sold.",
                            "If your product has no variations at all (just one size, one colour), you only need one SKU — it's simply your price (and, for a product, your stock count).",
                            "If it comes in different versions — e.g. Small/Medium/Large, or Red/Blue — each version is its own SKU, with its own price and its own stock count.",
                            "Example: a T-shirt in \"Red, Medium\" is a different SKU from \"Red, Large\". If Medium sells out, Large can still be bought, because Egoola tracks their stock separately.",
                        ],
                        "items_bn": [
                            "জমা দেওয়ার আগে প্রতিটি পণ্য বা গিগের অন্তত একটি SKU লাগবে — এটি ছাড়া এর কোনো দাম নেই, এবং দাম ছাড়া কিছু বিক্রি করা যায় না।",
                            "আপনার পণ্যের যদি কোনো ভিন্ন সংস্করণ না থাকে (শুধু এক সাইজ, এক রঙ), তাহলে আপনার শুধু একটি SKU লাগবে — এটি শুধুই আপনার দাম (এবং পণ্যের ক্ষেত্রে, স্টক সংখ্যা)।",
                            "এটি যদি বিভিন্ন সংস্করণে আসে — যেমন ছোট/মাঝারি/বড়, অথবা লাল/নীল — তাহলে প্রতিটি সংস্করণ তার নিজস্ব দাম ও স্টক সহ আলাদা একটি SKU।",
                            "উদাহরণ: \"লাল, মাঝারি\" একটি টি-শার্ট \"লাল, বড়\" থেকে আলাদা SKU। মাঝারি সাইজ শেষ হয়ে গেলেও বড় সাইজ কেনা যাবে, কারণ Egoola তাদের স্টক আলাদাভাবে হিসাব রাখে।",
                        ],
                    },
                    {
                        "type": "note",
                        "tone": "info",
                        "text_en": "All SKUs on the same product must use the same set of variant types. For example, if one SKU has a \"Size\", every SKU on that product must have a \"Size\" too — you can't mix some with Size and some without.",
                        "text_bn": "একই পণ্যের সব SKU-তে একই ধরনের ভ্যারিয়েন্ট থাকতে হবে। যেমন, একটি SKU-তে \"সাইজ\" থাকলে, সেই পণ্যের প্রতিটি SKU-তেও \"সাইজ\" থাকতে হবে — কিছুতে থাকবে কিছুতে থাকবে না, এটা চলবে না।",
                    },
                    {
                        "type": "words",
                        "title_en": "Fields on a SKU",
                        "title_bn": "একটি SKU-এর ঘরগুলো",
                        "items_en": [
                            {"term": "Price", "means": "What a buyer pays for this exact version. Required."},
                            {"term": "Discounted price", "means": "Optional. A temporary lower price — it must be lower than the regular price."},
                            {"term": "Discount start/end date", "means": "Optional. The dates the discounted price is active. The end date must be after the start date."},
                            {"term": "Stock quantity", "means": "Product only. How many of this exact version you currently have in hand."},
                            {"term": "Price type", "means": "Gig only, and required. What kind of pricing this is, e.g. \"Per hour\" or \"Fixed\" — a gig can have only one SKU per price type."},
                        ],
                        "items_bn": [
                            {"term": "দাম", "means": "এই নির্দিষ্ট সংস্করণের জন্য ক্রেতা যা পরিশোধ করবেন। আবশ্যক।"},
                            {"term": "ছাড়ের দাম", "means": "ঐচ্ছিক। একটি সাময়িক কম দাম — এটি অবশ্যই নিয়মিত দামের চেয়ে কম হতে হবে।"},
                            {"term": "ছাড়ের শুরু/শেষ তারিখ", "means": "ঐচ্ছিক। যে তারিখগুলোতে ছাড়ের দাম কার্যকর থাকবে। শেষ তারিখ শুরুর তারিখের পরে হতে হবে।"},
                            {"term": "স্টক পরিমাণ", "means": "শুধু পণ্যের জন্য। এই নির্দিষ্ট সংস্করণের কতগুলো আপনার কাছে এখন আছে।"},
                            {"term": "দামের ধরন", "means": "শুধু গিগের জন্য, এবং আবশ্যক। এটি কী ধরনের দাম, যেমন \"প্রতি ঘণ্টা\" বা \"নির্দিষ্ট\" — একটি গিগে প্রতিটি দামের ধরনে একটিমাত্র SKU থাকতে পারবে।"},
                        ],
                    },
                    {
                        "type": "faq",
                        "items_en": [
                            {"q": "Do I have to add variants or multiple SKUs?", "a": "No. If you sell only one version, add one SKU and you're done."},
                            {"q": "Can two SKUs of the same product have the exact same Size and Colour?", "a": "No — each combination of variant values must be unique within one product."},
                            {"q": "I offer a gig with 2 pricing options (e.g. \"Per hour\" and \"Fixed\") — is that 2 SKUs?", "a": "Yes — add one SKU per price type. You can't have two SKUs with the same price type on one gig."},
                        ],
                        "items_bn": [
                            {"q": "আমাকে কি ভ্যারিয়েন্ট বা একাধিক SKU যোগ করতে হবে?", "a": "না। আপনি যদি শুধু একটি সংস্করণ বিক্রি করেন, একটি SKU যোগ করলেই হবে।"},
                            {"q": "একই পণ্যের দুটি SKU-তে কি একই সাইজ ও রঙ থাকতে পারে?", "a": "না — একটি পণ্যের মধ্যে প্রতিটি ভ্যারিয়েন্ট মানের সমন্বয় অবশ্যই ভিন্ন হতে হবে।"},
                            {"q": "আমার গিগে ২টি দামের ধরন আছে (যেমন \"প্রতি ঘণ্টা\" ও \"নির্দিষ্ট\") — এটি কি ২টি SKU?", "a": "হ্যাঁ — প্রতিটি দামের ধরনের জন্য একটি করে SKU যোগ করুন। একই গিগে একই দামের ধরনের দুটি SKU থাকতে পারবে না।"},
                        ],
                    },
                ],
            },
            {
                "id": "quantity-prices",
                "title_en": "Quantity prices (wholesale discounts) — Product only",
                "title_bn": "পরিমাণভিত্তিক দাম (পাইকারি ছাড়) — শুধু পণ্যের জন্য",
                "intro_en": "If you sell cheaper per piece when someone buys more, you can set that up as quantity price tiers on a product's SKU. This is not available for a gig or job.",
                "intro_bn": "কেউ বেশি পরিমাণে কিনলে আপনি যদি প্রতি পিসে কম দাম রাখেন, তাহলে আপনি পণ্যের SKU-তে পরিমাণভিত্তিক দামের স্তর ঠিক করতে পারেন। এটি গিগ বা জবের জন্য পাওয়া যায় না।",
                "blocks": [
                    {
                        "type": "points",
                        "title_en": "How it works",
                        "title_bn": "এটি কীভাবে কাজ করে",
                        "items_en": [
                            "Each tier covers a quantity range (e.g. \"1 to 9 pieces\") with its own price for that range.",
                            "Tiers cannot overlap — each quantity can only fall into one tier.",
                            "Only your last (highest) tier can be left open-ended (\"200 and above\"); every tier before it must have both a minimum and a maximum.",
                        ],
                        "items_bn": [
                            "প্রতিটি স্তর একটি পরিমাণের সীমা জুড়ে থাকে (যেমন \"১ থেকে ৯ পিস\") এবং সেই সীমার জন্য নিজস্ব দাম থাকে।",
                            "স্তরগুলো একে অপরের সাথে ওভারল্যাপ করতে পারবে না — প্রতিটি পরিমাণ শুধু একটি স্তরে পড়তে পারবে।",
                            "শুধু আপনার শেষ (সবচেয়ে বড়) স্তরটি খোলা রাখা যায় (\"২০০ এবং তার বেশি\"); এর আগের প্রতিটি স্তরে অবশ্যই একটি সর্বনিম্ন ও একটি সর্বোচ্চ সীমা থাকতে হবে।",
                        ],
                    },
                    {
                        "type": "words",
                        "title_en": "Example",
                        "title_bn": "উদাহরণ",
                        "items_en": [
                            {"term": "1 – 9 pieces", "means": "৳750 each"},
                            {"term": "10 – 49 pieces", "means": "৳720 each"},
                            {"term": "200 pieces and above", "means": "৳650 each"},
                        ],
                        "items_bn": [
                            {"term": "১ – ৯ পিস", "means": "৳৭৫০ প্রতিটি"},
                            {"term": "১০ – ৪৯ পিস", "means": "৳৭২০ প্রতিটি"},
                            {"term": "২০০ পিস এবং তার বেশি", "means": "৳৬৫০ প্রতিটি"},
                        ],
                    },
                ],
            },
            {
                "id": "gig",
                "title_en": "Adding a Gig (service)",
                "title_bn": "গিগ (সেবা) যোগ করা",
                "intro_en": "A Gig is a service you offer, like repair, cleaning, or tutoring — no shipping involved.",
                "intro_bn": "গিগ হলো একটি সেবা যা আপনি দেন, যেমন মেরামত, পরিষ্কার, বা টিউশনি — এখানে কোনো পণ্য পাঠাতে হয় না।",
                "blocks": [
                    {
                        "type": "steps",
                        "title_en": "How to add a gig",
                        "title_bn": "গিগ যোগ করার ধাপ",
                        "steps_en": [
                            "Open \"Listing\" > \"Gig\" from the menu.",
                            "Tap \"Add Gig\".",
                            "Describe the service you offer, and pick an active service category.",
                            "Set your price, and the price type (e.g. per hour, fixed) — this is required for a gig.",
                            "Set how many days you need to deliver it (0 or more), and mark it \"Urgent\" if it is.",
                            "Submit it for review — same checking process as a product.",
                        ],
                        "steps_bn": [
                            "মেনু থেকে \"লিস্টিং\" > \"গিগ\" খুলুন।",
                            "\"গিগ যোগ করুন\" চাপুন।",
                            "আপনি কী সেবা দেন তা লিখুন, এবং একটি সক্রিয় সেবা ক্যাটাগরি বেছে নিন।",
                            "দাম এবং দামের ধরন (যেমন প্রতি ঘণ্টা, নির্দিষ্ট) লিখুন — গিগের জন্য এটি আবশ্যক।",
                            "ডেলিভারি দিতে কত দিন লাগবে তা লিখুন (০ বা তার বেশি), এবং জরুরি হলে \"জরুরি\" চিহ্নিত করুন।",
                            "যাচাইয়ের জন্য জমা দিন — পণ্যের মতোই একই প্রক্রিয়া।",
                        ],
                    },
                    {
                        "type": "points",
                        "title_en": "Extra details that matter for a gig",
                        "title_bn": "গিগের জন্য গুরুত্বপূর্ণ অতিরিক্ত তথ্য",
                        "items_en": [
                            "No stock quantity, no variants — a gig only has a price per price type.",
                            "Only one price for each price type (e.g. you can't add \"per hour\" twice).",
                            "\"Package includes\" (what's included in the price) is optional but recommended — it helps buyers know exactly what they get.",
                        ],
                        "items_bn": [
                            "স্টক পরিমাণ বা ভ্যারিয়েন্ট নেই — গিগের শুধু প্রতিটি দামের ধরন অনুযায়ী একটি দাম থাকে।",
                            "প্রতিটি দামের ধরনে একটিই দাম (যেমন \"প্রতি ঘণ্টা\" দুইবার যোগ করা যাবে না)।",
                            "\"প্যাকেজে যা আছে\" (দামের মধ্যে কী কী পাওয়া যাবে) ঐচ্ছিক তবে দেওয়া ভালো — এতে ক্রেতা ঠিক কী পাবেন তা বুঝতে পারেন।",
                        ],
                    },
                    {
                        "type": "note",
                        "tone": "info",
                        "text_en": "A gig's \"price type\" works exactly like a product's SKU — see \"What is a SKU, and why does it matter\" above to understand how pricing options work.",
                        "text_bn": "গিগের \"দামের ধরন\" পণ্যের SKU-এর মতোই কাজ করে — দামের বিকল্পগুলো কীভাবে কাজ করে তা বুঝতে উপরে \"SKU কী, এবং এটি কেন গুরুত্বপূর্ণ\" অংশটি দেখুন।",
                    },
                    {
                        "type": "words",
                        "title_en": "The five price types",
                        "title_bn": "পাঁচ ধরনের দাম",
                        "items_en": [
                            {"term": "Hourly", "means": "Priced per hour of work."},
                            {"term": "Daily", "means": "Priced per day."},
                            {"term": "Weekly", "means": "Priced per week."},
                            {"term": "Monthly", "means": "Priced per month."},
                            {"term": "Fixed", "means": "One flat price for the whole service, no matter how long it takes."},
                        ],
                        "items_bn": [
                            {"term": "ঘণ্টাভিত্তিক", "means": "প্রতি ঘণ্টা কাজের জন্য দাম।"},
                            {"term": "দৈনিক", "means": "প্রতিদিনের জন্য দাম।"},
                            {"term": "সাপ্তাহিক", "means": "প্রতি সপ্তাহের জন্য দাম।"},
                            {"term": "মাসিক", "means": "প্রতি মাসের জন্য দাম।"},
                            {"term": "ফিক্সড (নির্দিষ্ট)", "means": "পুরো সেবার জন্য একটি নির্দিষ্ট দাম, যতক্ষণই লাগুক না কেন।"},
                        ],
                    },
                    {
                        "type": "note",
                        "tone": "info",
                        "text_en": "For Hourly/Daily/Weekly/Monthly, your price is only a rate — you don't set a fixed duration. The buyer chooses how many hours/days/weeks/months they need when they order, and pays rate × duration. Example: your \"Hourly\" rate is ৳500 — a buyer who books 3 hours pays ৳1,500. A \"Weekly\" rate of ৳12,000 booked for 2 weeks is ৳24,000. A \"Fixed\" price of ৳9,000 is always ৳9,000, however long it actually takes.",
                        "text_bn": "ঘণ্টাভিত্তিক/দৈনিক/সাপ্তাহিক/মাসিক দামের ক্ষেত্রে, আপনার দাম শুধু একটি হার — আপনি নির্দিষ্ট সময়কাল ঠিক করেন না। ক্রেতা অর্ডার করার সময় কত ঘণ্টা/দিন/সপ্তাহ/মাস দরকার তা বেছে নেন, এবং হার × সময়কাল অনুযায়ী পরিশোধ করেন। উদাহরণ: আপনার \"ঘণ্টাভিত্তিক\" হার ৳৫০০ — ৩ ঘণ্টা বুক করা ক্রেতা ৳১,৫০০ পরিশোধ করবেন। \"সাপ্তাহিক\" হার ৳১২,০০০ হলে ২ সপ্তাহের জন্য ৳২৪,০০০ হবে। \"ফিক্সড\" দাম ৳৯,০০০ হলে যতক্ষণই লাগুক না কেন সবসময় ৳৯,০০০ থাকবে।",
                    },
                ],
            },
        ],
    },
    {
        "slug": "jobs",
        "icon": "jobs",
        "order": 30,
        "title_en": "Jobs & Bidding",
        "title_bn": "জব ও বিডিং",
        "summary_en": "How jobs and bids work, every bid status, and what happens if a job is cancelled.",
        "summary_bn": "জব ও বিড কীভাবে কাজ করে, প্রতিটি বিডের স্ট্যাটাস, এবং জব বাতিল হলে কী হয়।",
        "sections": [
            {
                "id": "what",
                "title_en": "What a Job is",
                "title_bn": "জব কী",
                "intro_en": "A buyer posts a Job when they need something done but don't know the price yet — sellers then bid (offer a price) to win the work.",
                "intro_bn": "ক্রেতার কোনো কাজ দরকার কিন্তু দাম এখনো ঠিক করেননি — তখন তিনি জব পোস্ট করেন। বিক্রেতারা সেই কাজের জন্য দাম প্রস্তাব (বিড) করেন।",
                "blocks": [
                    {
                        "type": "words",
                        "title_en": "Every job status",
                        "title_bn": "জবের প্রতিটি স্ট্যাটাস",
                        "items_en": [
                            {"term": "Open for bidding", "means": "Live on the job board — you can bid on it."},
                            {"term": "Draft", "means": "The buyer paused it. No new bids can be sent, but bids already placed are untouched. It may reopen later."},
                            {"term": "Pending", "means": "The buyer is in the middle of reopening it — a short in-between step. Not yet visible to you on the job board."},
                            {"term": "In progress", "means": "A bid has been accepted — the work is underway."},
                            {"term": "Completed", "means": "The work is finished."},
                            {"term": "Cancelled", "means": "The buyer called it off entirely. It cannot be reopened — the buyer would need to post a new job."},
                        ],
                        "items_bn": [
                            {"term": "ওপেন ফর বিডিং", "means": "জব বোর্ডে লাইভ আছে — আপনি এতে বিড করতে পারবেন।"},
                            {"term": "ড্রাফট", "means": "ক্রেতা এটি থামিয়ে দিয়েছেন। নতুন বিড পাঠানো যাবে না, তবে আগে পাঠানো বিডগুলো অপরিবর্তিত থাকবে। এটি পরে আবার চালু হতে পারে।"},
                            {"term": "পেন্ডিং", "means": "ক্রেতা এটি আবার চালু করার মাঝপথে আছেন — একটি সংক্ষিপ্ত মধ্যবর্তী ধাপ। এখনো জব বোর্ডে আপনার কাছে দেখা যাচ্ছে না।"},
                            {"term": "ইন প্রোগ্রেস (চলমান)", "means": "একটি বিড গৃহীত হয়েছে — কাজ চলছে।"},
                            {"term": "কমপ্লিটেড", "means": "কাজ শেষ হয়ে গেছে।"},
                            {"term": "ক্যানসেলড", "means": "ক্রেতা এটি সম্পূর্ণভাবে বাতিল করেছেন। এটি আবার চালু করা যাবে না — ক্রেতাকে নতুন জব পোস্ট করতে হবে।"},
                        ],
                    },
                    {
                        "type": "note",
                        "tone": "info",
                        "text_en": "If a job suddenly disappears from the board and later comes back, it's usually just the buyer pausing and reopening it — nothing you did caused it.",
                        "text_bn": "কোনো জব হঠাৎ বোর্ড থেকে হারিয়ে গিয়ে পরে আবার ফিরে এলে, এটি সাধারণত ক্রেতার থামানো ও আবার চালু করার কারণেই হয় — আপনার করা কিছুর জন্য নয়।",
                    },
                    {
                        "type": "steps",
                        "title_en": "How to bid on a job",
                        "title_bn": "জবে বিড করার ধাপ",
                        "steps_en": [
                            "Open \"Jobs\" > \"Job board\" to see jobs that are open for bidding.",
                            "Tap a job to read what the buyer needs.",
                            "Tap \"Bid\" and enter at least one price offer and a short message.",
                            "Wait for the buyer to accept or reject your bid.",
                        ],
                        "steps_bn": [
                            "\"জব\" > \"জব বোর্ড\" খুলে বিডের জন্য খোলা জবগুলো দেখুন।",
                            "ক্রেতার কী দরকার তা পড়তে জবটিতে চাপুন।",
                            "\"বিড\" চাপুন এবং অন্তত একটি দামের প্রস্তাব ও একটি ছোট বার্তা লিখুন।",
                            "ক্রেতা আপনার বিড গ্রহণ বা বাতিল করা পর্যন্ত অপেক্ষা করুন।",
                        ],
                    },
                    {
                        "type": "words",
                        "title_en": "What you fill in on a bid",
                        "title_bn": "বিডে আপনি কী কী পূরণ করেন",
                        "items_en": [
                            {"term": "Price tiers", "means": "You can offer more than one price option in the same bid — e.g. a cheaper, basic option and a pricier, premium one. The buyer picks whichever tier they like when they accept."},
                            {"term": "Message", "means": "A short note explaining your offer — your experience, your timeline, or why you're a good fit. This is what helps convince the buyer to pick you."},
                            {"term": "Proposed start/finish", "means": "Optional. If you know roughly when you could start and finish, add it — it helps the buyer compare offers."},
                        ],
                        "items_bn": [
                            {"term": "দামের স্তর (প্রাইস টিয়ার)", "means": "একই বিডে আপনি একাধিক দামের বিকল্প দিতে পারেন — যেমন একটি সস্তা, সাধারণ বিকল্প এবং একটি দামি, প্রিমিয়াম বিকল্প। ক্রেতা গ্রহণ করার সময় যেকোনো একটি স্তর বেছে নিতে পারেন।"},
                            {"term": "বার্তা", "means": "আপনার প্রস্তাব ব্যাখ্যা করে একটি ছোট বার্তা — আপনার অভিজ্ঞতা, সময়সীমা, অথবা কেন আপনি উপযুক্ত। এটিই ক্রেতাকে আপনাকে বেছে নিতে সহায়তা করে।"},
                            {"term": "প্রস্তাবিত শুরু/শেষের সময়", "means": "ঐচ্ছিক। আনুমানিক কবে শুরু ও শেষ করতে পারবেন তা জানা থাকলে যোগ করুন — এটি ক্রেতাকে প্রস্তাবগুলো তুলনা করতে সাহায্য করে।"},
                        ],
                    },
                    {
                        "type": "words",
                        "title_en": "Every bid status",
                        "title_bn": "বিডের প্রতিটি স্ট্যাটাস",
                        "items_en": [
                            {"term": "Pending", "means": "Sent, waiting for the buyer's decision. You can still edit or cancel it."},
                            {"term": "Accepted", "means": "The buyer chose your bid. The job becomes yours and moves to \"In progress\". You can no longer edit or cancel it."},
                            {"term": "Rejected", "means": "The buyer chose someone else, or an admin undid an earlier acceptance."},
                            {"term": "Cancelled", "means": "You withdrew it yourself, or the whole job was cancelled."},
                            {"term": "Completed", "means": "You finished the job and it was marked complete."},
                        ],
                        "items_bn": [
                            {"term": "পেন্ডিং", "means": "পাঠানো হয়েছে, ক্রেতার সিদ্ধান্তের অপেক্ষায়। আপনি এখনো এটি পরিবর্তন বা বাতিল করতে পারবেন।"},
                            {"term": "অ্যাকসেপ্টেড (গৃহীত)", "means": "ক্রেতা আপনার বিড বেছে নিয়েছেন। জবটি আপনার হয়ে যায় এবং \"চলমান\" অবস্থায় যায়। এখন আর এটি পরিবর্তন বা বাতিল করা যাবে না।"},
                            {"term": "রিজেক্টেড", "means": "ক্রেতা অন্য কাউকে বেছে নিয়েছেন, অথবা অ্যাডমিন আগের গ্রহণ বাতিল করেছেন।"},
                            {"term": "ক্যানসেলড", "means": "আপনি নিজেই এটি তুলে নিয়েছেন, অথবা পুরো জবটি বাতিল হয়ে গেছে।"},
                            {"term": "কমপ্লিটেড", "means": "আপনি কাজ শেষ করেছেন এবং এটি সম্পন্ন হিসেবে চিহ্নিত হয়েছে।"},
                        ],
                    },
                    {
                        "type": "points",
                        "title_en": "Rules you should know",
                        "title_bn": "যে নিয়মগুলো জানা দরকার",
                        "items_en": [
                            "You can only have one \"live\" bid (Pending or Accepted) on the same job at a time.",
                            "If your bid gets Rejected or Cancelled, you can bid on that same job again.",
                            "You can edit or cancel a bid only while it is still Pending.",
                            "When the buyer accepts one seller's bid, every other Pending bid on that job automatically becomes Rejected — this happens for everyone at once, it isn't personal.",
                        ],
                        "items_bn": [
                            "একই সময়ে একই জবে আপনার শুধু একটি \"লাইভ\" বিড (পেন্ডিং বা অ্যাকসেপ্টেড) থাকতে পারবে।",
                            "আপনার বিড রিজেক্টেড বা ক্যানসেলড হলে, আপনি একই জবে আবার বিড করতে পারবেন।",
                            "বিড শুধুমাত্র পেন্ডিং থাকা অবস্থায় পরিবর্তন বা বাতিল করতে পারবেন।",
                            "ক্রেতা যখন একজন বিক্রেতার বিড গ্রহণ করেন, তখন সেই জবের অন্য সব পেন্ডিং বিড নিজে থেকেই রিজেক্টেড হয়ে যায় — এটি সবার ক্ষেত্রেই একসাথে হয়, এটি ব্যক্তিগত কিছু নয়।",
                        ],
                    },
                ],
            },
            {
                "id": "tracking",
                "title_en": "Keeping track, and what can go wrong",
                "title_bn": "খোঁজ রাখা, এবং কী ভুল হতে পারে",
                "intro_en": "\"My jobs\" and \"My bids\" show you everything, and a job can sometimes be cancelled or undone after you've already won it.",
                "intro_bn": "\"আমার জব\" ও \"আমার বিড\"-এ আপনি সব কিছু দেখতে পাবেন, এবং জেতার পরেও মাঝে মাঝে জব বাতিল বা পূর্বাবস্থায় ফিরতে পারে।",
                "blocks": [
                    {
                        "type": "points",
                        "title_en": "Keep track of your bids",
                        "title_bn": "আপনার বিডগুলো দেখুন",
                        "items_en": [
                            "\"My jobs\" shows jobs you have already won and are working on.",
                            "\"My bids\" shows every bid you sent and its current status — it also has a filter to show only the jobs you actually won.",
                        ],
                        "items_bn": [
                            "\"আমার জব\" এ আপনি জিতে কাজ করছেন এমন জবগুলো দেখাবে।",
                            "\"আমার বিড\" এ আপনার পাঠানো প্রতিটি বিড ও তার বর্তমান অবস্থা দেখাবে — এতে শুধু আপনার জেতা জবগুলো দেখানোর জন্য একটি ফিল্টারও আছে।",
                        ],
                    },
                    {
                        "type": "faq",
                        "items_en": [
                            {
                                "q": "The buyer cancelled the job after accepting my bid — what happens to my bid?",
                                "a": "Your bid becomes Cancelled, not Rejected — this is not a mark against you, the whole job was called off.",
                            },
                            {
                                "q": "Can an admin undo a job after it was already given to me?",
                                "a": "Yes, in rare cases. If that happens, your bid becomes Rejected (with a note explaining why), the job reopens for bidding, and you would need to place a fresh bid to be considered again.",
                            },
                            {
                                "q": "Can I withdraw my bid after the buyer has already accepted it?",
                                "a": "No — once a bid is Accepted, only the buyer or an admin can undo the hire. You can only cancel a bid while it is still Pending.",
                            },
                            {
                                "q": "A job I was working on got Cancelled — can I ask the buyer to reopen it?",
                                "a": "No, a Cancelled job cannot be reopened. The buyer would need to post a brand new job if they still need the work done.",
                            },
                            {
                                "q": "Can I message the buyer directly about a job?",
                                "a": "Not yet — there is no in-app chat between a buyer and a hired seller today. Use your bid's message to say everything important upfront.",
                            },
                        ],
                        "items_bn": [
                            {
                                "q": "ক্রেতা আমার বিড গ্রহণ করার পর জবটি বাতিল করে দিলেন — আমার বিডের কী হবে?",
                                "a": "আপনার বিড রিজেক্টেড না হয়ে ক্যানসেলড হবে — এটি আপনার বিরুদ্ধে কোনো দাগ নয়, পুরো জবটিই বাতিল হয়ে গেছে।",
                            },
                            {
                                "q": "আমাকে কাজ দেওয়ার পরেও কি অ্যাডমিন তা বাতিল করতে পারেন?",
                                "a": "হ্যাঁ, কদাচিৎ এমন হতে পারে। এমন হলে আপনার বিড রিজেক্টেড হবে (কারণ জানিয়ে), জবটি আবার বিডের জন্য খুলে যাবে, এবং আবার বিবেচিত হতে হলে আপনাকে নতুন করে বিড করতে হবে।",
                            },
                            {
                                "q": "ক্রেতা গ্রহণ করার পরেও কি আমি আমার বিড তুলে নিতে পারি?",
                                "a": "না — একবার বিড অ্যাকসেপ্টেড হয়ে গেলে, শুধু ক্রেতা বা অ্যাডমিনই এই নিয়োগ বাতিল করতে পারেন। বিড শুধুমাত্র পেন্ডিং থাকা অবস্থায় আপনি বাতিল করতে পারবেন।",
                            },
                            {
                                "q": "আমি যে জবে কাজ করছিলাম সেটি বাতিল হয়ে গেছে — আমি কি ক্রেতাকে এটি আবার চালু করতে বলতে পারি?",
                                "a": "না, বাতিল হওয়া জব আবার চালু করা যায় না। কাজটি এখনও দরকার হলে ক্রেতাকে একটি নতুন জব পোস্ট করতে হবে।",
                            },
                            {
                                "q": "আমি কি সরাসরি ক্রেতাকে মেসেজ পাঠাতে পারি?",
                                "a": "এখনো না — ক্রেতা ও নিয়োগপ্রাপ্ত বিক্রেতার মধ্যে এখনো অ্যাপের ভেতরে কোনো চ্যাট নেই। গুরুত্বপূর্ণ সব কিছু আগে থেকেই আপনার বিডের বার্তায় লিখুন।",
                            },
                        ],
                    },
                ],
            },
        ],
    },
    {
        "slug": "orders",
        "icon": "orders",
        "order": 40,
        "title_en": "Orders",
        "title_bn": "অর্ডার",
        "summary_en": "Every order status, what payment status means, and how job orders are different.",
        "summary_bn": "অর্ডারের প্রতিটি স্ট্যাটাস, পেমেন্ট স্ট্যাটাসের অর্থ, এবং জব অর্ডার কীভাবে ভিন্ন।",
        "sections": [
            {
                "id": "flow",
                "title_en": "Product & Gig order flow",
                "title_bn": "পণ্য ও গিগ অর্ডারের প্রক্রিয়া",
                "intro_en": "Every product or gig order moves through the same stages, and you can only move it forward one step at a time.",
                "intro_bn": "প্রতিটি পণ্য বা গিগ অর্ডার একই ধাপগুলো দিয়ে যায়, এবং আপনি একবারে শুধু একধাপ এগোতে পারবেন।",
                "blocks": [
                    {
                        "type": "steps",
                        "title_en": "What you can do, in order",
                        "title_bn": "করণীয়, ধাপে ধাপে",
                        "steps_en": [
                            "A buyer places an order — it starts as \"Pending\". Open \"Orders\" to see it.",
                            "While Pending, you must Accept it, or Reject it (a reason is required for a reject, and the buyer will see it). You cannot reject it after this stage.",
                            "Once Accepted, mark it \"In progress\" when you start preparing it.",
                            "Mark it \"Shipped\" once you have sent it out — this step applies even to a Gig (service), so mark it when you've started delivering the service.",
                            "Mark it \"Delivered\" once it has reached the buyer. For a cash-on-delivery order, this also automatically marks the payment as Paid.",
                        ],
                        "steps_bn": [
                            "ক্রেতা অর্ডার করলে এটি \"পেন্ডিং\" অবস্থায় শুরু হয়। \"অর্ডার\" খুলে তা দেখুন।",
                            "পেন্ডিং থাকা অবস্থায়, আপনাকে এটি গ্রহণ করতে হবে, অথবা বাতিল করতে হবে (বাতিল করলে কারণ লিখতে হবে, এবং ক্রেতা তা দেখবেন)। এই ধাপের পরে আর বাতিল করা যাবে না।",
                            "গৃহীত হওয়ার পর, তৈরি শুরু করলে \"প্রসেসিং\" হিসেবে চিহ্নিত করুন।",
                            "পাঠিয়ে দিলে \"পাঠানো হয়েছে\" চিহ্নিত করুন — গিগ (সেবা)-এর ক্ষেত্রেও এই ধাপ আসে, তাই সেবা দেওয়া শুরু করলে এটি চিহ্নিত করুন।",
                            "ক্রেতার কাছে পৌঁছালে \"পৌঁছে গেছে\" চিহ্নিত করুন। ক্যাশ-অন-ডেলিভারি অর্ডারের ক্ষেত্রে, এতে পেমেন্টও স্বয়ংক্রিয়ভাবে \"পরিশোধিত\" হয়ে যায়।",
                        ],
                    },
                    {
                        "type": "points",
                        "title_en": "What the buyer can do",
                        "title_bn": "ক্রেতা কী করতে পারেন",
                        "items_en": [
                            "A buyer can cancel the order themselves any time before you mark it \"Shipped\" (while Pending, Accepted, or In progress).",
                            "Once you mark it Shipped, the buyer can no longer cancel it.",
                        ],
                        "items_bn": [
                            "আপনি \"পাঠানো হয়েছে\" চিহ্নিত করার আগ পর্যন্ত (পেন্ডিং, গৃহীত, অথবা প্রসেসিং অবস্থায়) ক্রেতা নিজে অর্ডার বাতিল করতে পারেন।",
                            "আপনি \"পাঠানো হয়েছে\" চিহ্নিত করার পর ক্রেতা আর তা বাতিল করতে পারবেন না।",
                        ],
                    },
                    {
                        "type": "note",
                        "tone": "warn",
                        "text_en": "\"Completed\" and \"Disputed\" are set by an admin only — you (and the buyer) cannot set these yourselves. Once an order is Disputed, you cannot take any action on it — contact support and answer the admin's questions honestly and quickly.",
                        "text_bn": "\"সম্পন্ন\" এবং \"বিরোধপূর্ণ\" শুধু অ্যাডমিন নির্ধারণ করেন — আপনি (এবং ক্রেতা) নিজে এগুলো সেট করতে পারবেন না। একটি অর্ডার \"বিরোধপূর্ণ\" হয়ে গেলে আপনি তাতে কোনো পদক্ষেপ নিতে পারবেন না — সাপোর্টে যোগাযোগ করুন এবং অ্যাডমিনের প্রশ্নের সৎ ও দ্রুত উত্তর দিন।",
                    },
                    {
                        "type": "words",
                        "title_en": "The money fields on an order",
                        "title_bn": "অর্ডারের টাকার ঘরগুলো",
                        "items_en": [
                            {"term": "Total", "means": "The full price of everything in the order, before any discount."},
                            {"term": "Subtotal", "means": "The total after any discount is taken off."},
                            {"term": "Discount", "means": "Any order-level discount applied — right now this is always 0, as coupon codes aren't available yet."},
                            {"term": "Delivery cost", "means": "Shipping charge — right now this is always 0, as delivery charges aren't set up yet."},
                            {"term": "Payable", "means": "What the buyer actually owes: Subtotal + Delivery cost − Discount. Since Discount and Delivery cost are both 0 today, Payable currently equals the Subtotal."},
                        ],
                        "items_bn": [
                            {"term": "টোটাল", "means": "কোনো ছাড় ছাড়া অর্ডারের সব কিছুর সম্পূর্ণ দাম।"},
                            {"term": "সাবটোটাল", "means": "ছাড় বাদ দেওয়ার পর মোট দাম।"},
                            {"term": "ছাড়", "means": "অর্ডার-স্তরের কোনো ছাড় প্রয়োগ হলে — এখন এটি সবসময় ০, কারণ কুপন কোড এখনো চালু হয়নি।"},
                            {"term": "ডেলিভারি খরচ", "means": "পাঠানোর খরচ — এখন এটি সবসময় ০, কারণ ডেলিভারি চার্জ এখনো ঠিক করা হয়নি।"},
                            {"term": "পেয়েবল (পরিশোধযোগ্য)", "means": "ক্রেতা আসলে কত পরিশোধ করবেন: সাবটোটাল + ডেলিভারি খরচ − ছাড়। যেহেতু ছাড় ও ডেলিভারি খরচ এখন উভয়ই ০, তাই পেয়েবল এখন সাবটোটালের সমান।"},
                        ],
                    },
                    {
                        "type": "points",
                        "title_en": "Good to know",
                        "title_bn": "জেনে রাখা ভালো",
                        "items_en": [
                            "Every item inside an order keeps the title and price exactly as they were at the moment of the order — if you later change your listing's price, past orders are never rewritten.",
                            "The buyer's delivery address on an order is also locked in at order time — if the buyer edits or deletes their saved address afterward, it never changes what's shown on a past order.",
                            "An order's full status history is always visible on its detail page — every move it went through, who made it, and the exact reason given at that time for any reject or cancel.",
                            "You can filter your order list by status, order type, and a date range, and search it by the buyer's name, phone, or email.",
                        ],
                        "items_bn": [
                            "একটি অর্ডারের ভেতরের প্রতিটি আইটেম অর্ডার করার মুহূর্তের শিরোনাম ও দাম ঠিক সেভাবেই রাখে — পরে আপনি লিস্টিংয়ের দাম পরিবর্তন করলেও, আগের অর্ডার কখনো পরিবর্তন হয় না।",
                            "অর্ডারে ক্রেতার ডেলিভারি ঠিকানাও অর্ডার করার মুহূর্তেই লক হয়ে যায় — ক্রেতা পরে তার সংরক্ষিত ঠিকানা পরিবর্তন বা মুছে ফেললেও, এটি আগের অর্ডারে দেখানো তথ্য কখনো পরিবর্তন করে না।",
                            "একটি অর্ডারের সম্পূর্ণ স্ট্যাটাস ইতিহাস সবসময় এর বিস্তারিত পেজে দেখা যায় — এটি যেসব ধাপের মধ্য দিয়ে গেছে, কে করেছেন, এবং বাতিল বা রিজেক্ট করলে তখন দেওয়া সঠিক কারণ।",
                            "আপনি স্ট্যাটাস, অর্ডারের ধরন, এবং তারিখের সীমা দিয়ে আপনার অর্ডার তালিকা ফিল্টার করতে পারবেন, এবং ক্রেতার নাম, ফোন, বা ইমেইল দিয়ে খুঁজতে পারবেন।",
                        ],
                    },
                    {
                        "type": "faq",
                        "items_en": [
                            {"q": "Why can't I mark this order as Shipped?", "a": "It must already be In progress first — you can't skip a step. Mark it Accepted, then In progress, then Shipped, in that order."},
                            {"q": "The payment changed to Paid on its own — why?", "a": "This happens automatically, only when you mark an order Delivered, and only if the payment was still Due at that point (typical for cash on delivery)."},
                        ],
                        "items_bn": [
                            {"q": "আমি কেন এই অর্ডার \"পাঠানো হয়েছে\" চিহ্নিত করতে পারছি না?", "a": "এটি আগে অবশ্যই \"প্রসেসিং\" অবস্থায় থাকতে হবে — কোনো ধাপ এড়িয়ে যাওয়া যাবে না। প্রথমে \"গৃহীত\", তারপর \"প্রসেসিং\", তারপর \"পাঠানো হয়েছে\" — এই ক্রমে চিহ্নিত করুন।"},
                            {"q": "পেমেন্ট নিজে থেকেই \"পেইড\" হয়ে গেল — কেন?", "a": "এটি স্বয়ংক্রিয়ভাবে ঘটে, শুধু আপনি অর্ডার \"পৌঁছে গেছে\" চিহ্নিত করলে, এবং শুধু তখনই যদি সেই মুহূর্তে পেমেন্ট এখনো \"ডিউ\" থাকে (সাধারণত ক্যাশ-অন-ডেলিভারির ক্ষেত্রে)।"},
                        ],
                    },
                ],
            },
            {
                "id": "job-orders",
                "title_en": "Job orders are different",
                "title_bn": "জব অর্ডার ভিন্ন",
                "intro_en": "An order created from a won Job skips the usual start: it begins already \"In progress\", because the job itself was already underway the moment your bid was accepted.",
                "intro_bn": "জেতা জব থেকে তৈরি হওয়া অর্ডার সাধারণ শুরু এড়িয়ে যায়: এটি সরাসরি \"প্রসেসিং\" অবস্থায় শুরু হয়, কারণ আপনার বিড গৃহীত হওয়ার মুহূর্তেই জবটি শুরু হয়ে গিয়েছিল।",
                "blocks": [
                    {
                        "type": "points",
                        "title_en": "How it works",
                        "title_bn": "এটি কীভাবে কাজ করে",
                        "items_en": [
                            "No Pending/Accepted step, no Shipped/Delivered step — a job order only becomes \"Completed\" when you mark the job itself as complete.",
                            "If the job is cancelled, your order for it is cancelled too.",
                        ],
                        "items_bn": [
                            "পেন্ডিং/অ্যাকসেপ্টেড ধাপ নেই, পাঠানো/পৌঁছানো ধাপও নেই — জব অর্ডার তখনই \"সম্পন্ন\" হয় যখন আপনি জবটিকে সম্পন্ন হিসেবে চিহ্নিত করেন।",
                            "জব বাতিল হলে, এর অর্ডারও বাতিল হয়ে যায়।",
                        ],
                    },
                ],
            },
            {
                "id": "payment",
                "title_en": "Payment status",
                "title_bn": "পেমেন্ট স্ট্যাটাস",
                "intro_en": "An order's Payment status is separate from its order status — it only tracks whether the money has actually been received.",
                "intro_bn": "অর্ডারের পেমেন্ট স্ট্যাটাস অর্ডারের স্ট্যাটাস থেকে আলাদা — এটি শুধু টাকা আসলেই পাওয়া গেছে কিনা তা দেখায়।",
                "blocks": [
                    {
                        "type": "words",
                        "title_en": "Payment status words",
                        "title_bn": "পেমেন্ট স্ট্যাটাসের শব্দ",
                        "items_en": [
                            {"term": "Due", "means": "Not paid yet."},
                            {"term": "Initiated", "means": "The buyer started an online payment, not finished yet."},
                            {"term": "Paid", "means": "The money has been received."},
                            {"term": "Failed", "means": "The online payment did not go through."},
                            {"term": "Partially paid", "means": "Only part of the amount has been received."},
                        ],
                        "items_bn": [
                            {"term": "ডিউ (বাকি)", "means": "এখনো পরিশোধ হয়নি।"},
                            {"term": "ইনিশিয়েটেড", "means": "ক্রেতা অনলাইনে পেমেন্ট শুরু করেছেন, এখনো শেষ হয়নি।"},
                            {"term": "পেইড (পরিশোধিত)", "means": "টাকা পাওয়া গেছে।"},
                            {"term": "ফেইলড", "means": "অনলাইন পেমেন্ট সম্পন্ন হয়নি।"},
                            {"term": "পার্শিয়ালি পেইড", "means": "শুধু আংশিক টাকা পাওয়া গেছে।"},
                        ],
                    },
                    {
                        "type": "points",
                        "title_en": "What you can do",
                        "title_bn": "আপনি কী করতে পারেন",
                        "items_en": [
                            "You may mark an order's payment as \"Paid\" yourself — for example, if you collected cash outside the normal flow.",
                            "You cannot set it back to \"Due\" yourself — only an admin can undo a Paid mark.",
                            "A cash-on-delivery order is marked Paid automatically the moment you mark it Delivered.",
                        ],
                        "items_bn": [
                            "আপনি নিজে অর্ডারের পেমেন্ট \"পেইড\" হিসেবে চিহ্নিত করতে পারেন — যেমন, সাধারণ প্রক্রিয়ার বাইরে নগদ টাকা পেলে।",
                            "আপনি নিজে এটি আবার \"ডিউ\"-তে ফেরত আনতে পারবেন না — শুধু অ্যাডমিন একটি \"পেইড\" চিহ্ন পূর্বাবস্থায় ফেরাতে পারেন।",
                            "ক্যাশ-অন-ডেলিভারি অর্ডার \"পৌঁছে গেছে\" চিহ্নিত করার সাথে সাথেই স্বয়ংক্রিয়ভাবে \"পেইড\" হয়ে যায়।",
                        ],
                    },
                ],
            },
        ],
    },
    {
        "slug": "wallet",
        "icon": "wallet",
        "order": 50,
        "title_en": "Wallet & Payouts",
        "title_bn": "ওয়ালেট ও টাকা তোলা",
        "summary_en": "How commission is calculated, the difference between cash and online orders, and how to request a payout.",
        "summary_bn": "কমিশন কীভাবে হিসাব হয়, ক্যাশ ও অনলাইন অর্ডারের মধ্যে পার্থক্য, এবং কীভাবে টাকা তোলার অনুরোধ করবেন।",
        "sections": [
            {
                "id": "how-it-works",
                "title_en": "Cash orders vs. Online orders",
                "title_bn": "ক্যাশ অর্ডার বনাম অনলাইন অর্ডার",
                "intro_en": "Egoola keeps a small commission from each sale; the rest is yours. Who owes whom depends on how the buyer paid.",
                "intro_bn": "প্রতিটি বিক্রি থেকে Egoola একটি ছোট কমিশন রাখে; বাকিটা আপনার। কে কার কাছে পাওনা তা নির্ভর করে ক্রেতা কীভাবে টাকা দিয়েছেন তার ওপর।",
                "blocks": [
                    {
                        "type": "points",
                        "title_en": "The two cases",
                        "title_bn": "দুই ধরনের পরিস্থিতি",
                        "items_en": [
                            "Cash on delivery: you collect the full amount directly from the buyer, so you owe the platform its commission. This builds up as \"Due to platform\" — Egoola will ask you to settle this.",
                            "Online payment (card/mobile banking): the platform holds the buyer's money, so it owes you your share after commission. This builds up as \"Platform due\" — you can ask to withdraw it.",
                        ],
                        "items_bn": [
                            "ক্যাশ অন ডেলিভারি: আপনি ক্রেতার কাছ থেকে সরাসরি পুরো টাকা নেন, তাই আপনি প্ল্যাটফর্মের কমিশন পাওনা থাকেন। এটি \"প্ল্যাটফর্মের কাছে পাওনা\" হিসেবে জমা হয় — Egoola আপনাকে এটি পরিশোধ করতে বলবে।",
                            "অনলাইন পেমেন্ট (কার্ড/মোবাইল ব্যাংকিং): প্ল্যাটফর্ম ক্রেতার টাকা নিজের কাছে রাখে, তাই কমিশন বাদ দিয়ে বাকিটা আপনাকে দিতে হয়। এটি \"প্ল্যাটফর্ম পাওনা\" হিসেবে জমা হয় — আপনি এটি তোলার অনুরোধ করতে পারেন।",
                        ],
                    },
                    {
                        "type": "note",
                        "tone": "info",
                        "text_en": "A completed Job is always treated like a cash order for commission — since a job has no online payment step of its own yet (you and the buyer settle payment outside the app), a finished job's commission always goes into \"Due to platform\", never \"Platform due\".",
                        "text_bn": "কমিশনের ক্ষেত্রে একটি সম্পন্ন জবকে সবসময় ক্যাশ অর্ডারের মতো গণ্য করা হয় — কারণ জবের নিজস্ব কোনো অনলাইন পেমেন্ট ধাপ এখনো নেই (আপনি ও ক্রেতা অ্যাপের বাইরে নিজেরাই পেমেন্ট মিটিয়ে নেন), তাই একটি শেষ হওয়া জবের কমিশন সবসময় \"প্ল্যাটফর্মের কাছে পাওনা\"-তে যোগ হয়, কখনো \"প্ল্যাটফর্ম পাওনা\"-তে নয়।",
                    },
                    {
                        "type": "words",
                        "title_en": "Wallet numbers",
                        "title_bn": "ওয়ালেটের সংখ্যাগুলো",
                        "items_en": [
                            {"term": "Total earning", "means": "Everything you've ever earned from completed orders."},
                            {"term": "Total platform commission", "means": "The total commission Egoola has taken so far."},
                            {"term": "Due to platform", "means": "What you currently owe Egoola (from cash orders)."},
                            {"term": "Platform due", "means": "What Egoola currently owes you (from online orders) — this is what you can withdraw."},
                            {"term": "Total settled to platform", "means": "How much you've already paid Egoola in total."},
                            {"term": "Total paid out by platform", "means": "How much Egoola has already paid you in total."},
                        ],
                        "items_bn": [
                            {"term": "মোট আয়", "means": "সম্পন্ন অর্ডার থেকে আপনি এ পর্যন্ত যা আয় করেছেন।"},
                            {"term": "মোট প্ল্যাটফর্ম কমিশন", "means": "এ পর্যন্ত Egoola যে মোট কমিশন নিয়েছে।"},
                            {"term": "প্ল্যাটফর্মের কাছে পাওনা", "means": "আপনি বর্তমানে Egoola-কে যা পাওনা (ক্যাশ অর্ডার থেকে)।"},
                            {"term": "প্ল্যাটফর্ম পাওনা", "means": "Egoola বর্তমানে আপনাকে যা পাওনা (অনলাইন অর্ডার থেকে) — এটাই আপনি তুলতে পারবেন।"},
                            {"term": "মোট পরিশোধিত", "means": "আপনি Egoola-কে এ পর্যন্ত মোট যা পরিশোধ করেছেন।"},
                            {"term": "মোট পরিশোধ করা হয়েছে", "means": "Egoola আপনাকে এ পর্যন্ত মোট যা পরিশোধ করেছে।"},
                        ],
                    },
                    {
                        "type": "note",
                        "tone": "info",
                        "text_en": "Your commission rate can be a percentage or a flat amount, and it can be different for products, gigs, and jobs — and an admin can set you a special rate different from the usual one. Check \"Commission rate\" in your Wallet to see your own rates.",
                        "text_bn": "আপনার কমিশনের হার শতাংশ অথবা নির্দিষ্ট টাকার অঙ্ক হতে পারে, এবং পণ্য, গিগ ও জবের জন্য আলাদা আলাদা হতে পারে — এমনকি অ্যাডমিন আপনার জন্য সাধারণ হারের চেয়ে ভিন্ন একটি বিশেষ হারও ঠিক করে দিতে পারেন। আপনার নিজের হার দেখতে ওয়ালেটে \"কমিশন হার\" দেখুন।",
                    },
                    {
                        "type": "points",
                        "title_en": "A short waiting period before settling",
                        "title_bn": "মিটমাটের আগে একটি সংক্ষিপ্ত অপেক্ষার সময়",
                        "items_en": [
                            "Your \"Due to platform\" and \"Platform due\" numbers update the moment an order is Delivered/Completed — you'll see them change right away.",
                            "But actually settling them (you paying the platform, or the platform paying you) only opens up after a short waiting period, roughly 10 days, from that order — this protects against returns or disputes that might still come up.",
                        ],
                        "items_bn": [
                            "অর্ডার \"পৌঁছে গেছে\"/\"সম্পন্ন\" হওয়ার সাথে সাথেই আপনার \"প্ল্যাটফর্মের কাছে পাওনা\" ও \"প্ল্যাটফর্ম পাওনা\" সংখ্যা হালনাগাদ হয়ে যায় — আপনি তা সাথে সাথেই পরিবর্তিত দেখবেন।",
                            "কিন্তু আসল মিটমাট (আপনার প্ল্যাটফর্মকে পরিশোধ করা, বা প্ল্যাটফর্মের আপনাকে পরিশোধ করা) সেই অর্ডারের প্রায় ১০ দিনের একটি সংক্ষিপ্ত অপেক্ষার পরেই শুরু হয় — এটি ফেরত বা বিরোধের মতো পরবর্তীতে আসতে পারে এমন কিছু থেকে সুরক্ষা দেয়।",
                        ],
                    },
                    {
                        "type": "points",
                        "title_en": "Who actually moves the money",
                        "title_bn": "টাকা আসলে কে সরায়",
                        "items_en": [
                            "You cannot pay down \"Due to platform\" by yourself through the app — only an admin can record that your payment has been received (e.g. a bank transfer you made outside the app).",
                            "You can keep a permanent record of every order that earned you commission in your Wallet's \"Commission ledger\" — how much, which rate was used, which direction (owed by you or owed to you), and when it becomes eligible to settle.",
                        ],
                        "items_bn": [
                            "আপনি নিজে অ্যাপের মাধ্যমে \"প্ল্যাটফর্মের কাছে পাওনা\" পরিশোধ করতে পারবেন না — শুধু অ্যাডমিনই আপনার পরিশোধ (যেমন অ্যাপের বাইরে করা ব্যাংক ট্রান্সফার) গ্রহণ হয়েছে বলে নথিভুক্ত করতে পারেন।",
                            "আপনার ওয়ালেটের \"কমিশন লেজার\"-এ কমিশন অর্জনকারী প্রতিটি অর্ডারের একটি স্থায়ী রেকর্ড দেখতে পারবেন — কত টাকা, কোন হার ব্যবহৃত হয়েছে, কোন দিকে (আপনি পাওনা নাকি আপনার পাওনা), এবং কবে এটি মিটমাটের উপযুক্ত হবে।",
                        ],
                    },
                ],
            },
            {
                "id": "payout",
                "title_en": "Requesting a payout",
                "title_bn": "টাকা তোলার অনুরোধ",
                "intro_en": "You can ask to withdraw any amount up to your current \"Platform due\".",
                "intro_bn": "আপনার বর্তমান \"প্ল্যাটফর্ম পাওনা\" পর্যন্ত যেকোনো পরিমাণ টাকা তোলার অনুরোধ করতে পারেন।",
                "blocks": [
                    {
                        "type": "steps",
                        "title_en": "How to request a payout",
                        "title_bn": "টাকা তোলার অনুরোধ করার ধাপ",
                        "steps_en": [
                            "Open \"Wallet\".",
                            "Tap \"Request payout\".",
                            "Enter how much you want to withdraw — it cannot be more than your \"Platform due\" amount.",
                            "Submit, and wait for the admin to approve and pay you.",
                        ],
                        "steps_bn": [
                            "\"ওয়ালেট\" খুলুন।",
                            "\"টাকা তোলার অনুরোধ\" চাপুন।",
                            "কত টাকা তুলতে চান তা লিখুন — এটি আপনার \"প্ল্যাটফর্ম পাওনা\" পরিমাণের বেশি হতে পারবে না।",
                            "জমা দিন, এবং অ্যাডমিন অনুমোদন করে টাকা পাঠানো পর্যন্ত অপেক্ষা করুন।",
                        ],
                    },
                    {
                        "type": "words",
                        "title_en": "Payout request status",
                        "title_bn": "টাকা তোলার অনুরোধের স্ট্যাটাস",
                        "items_en": [
                            {"term": "Pending", "means": "Waiting for the admin to decide."},
                            {"term": "Approved", "means": "The admin paid you — check \"Total paid out\" and \"Platform due\" to confirm."},
                            {"term": "Rejected", "means": "The admin did not approve it this time — check the note for why."},
                        ],
                        "items_bn": [
                            {"term": "পেন্ডিং", "means": "অ্যাডমিনের সিদ্ধান্তের অপেক্ষায়।"},
                            {"term": "অনুমোদিত", "means": "অ্যাডমিন আপনাকে টাকা পাঠিয়েছেন — নিশ্চিত হতে \"মোট পরিশোধ করা হয়েছে\" ও \"প্ল্যাটফর্ম পাওনা\" দেখুন।"},
                            {"term": "রিজেক্টেড", "means": "অ্যাডমিন এবার অনুমোদন করেননি — কেন তা জানতে নোট দেখুন।"},
                        ],
                    },
                    {
                        "type": "faq",
                        "items_en": [
                            {
                                "q": "Is there a minimum amount I must request?",
                                "a": "No fixed minimum — any amount greater than zero is allowed, as long as it isn't more than your Platform due.",
                            },
                            {
                                "q": "Do I have to attach anything to my request?",
                                "a": "No, an attachment is optional, not required.",
                            },
                            {
                                "q": "How long does a payout take?",
                                "a": "An admin reviews every request by hand, so it is not instant — check \"Your payout requests\" to see its status, and once it is decided, it cannot be reopened.",
                            },
                        ],
                        "items_bn": [
                            {
                                "q": "আমাকে কি সর্বনিম্ন একটি নির্দিষ্ট পরিমাণ অনুরোধ করতে হবে?",
                                "a": "কোনো নির্দিষ্ট সর্বনিম্ন সীমা নেই — শূন্যের চেয়ে বেশি যেকোনো পরিমাণ চলবে, যতক্ষণ তা আপনার প্ল্যাটফর্ম পাওনার বেশি না হয়।",
                            },
                            {
                                "q": "অনুরোধের সাথে কি কিছু যুক্ত করতে হবে?",
                                "a": "না, কোনো সংযুক্তি ঐচ্ছিক, বাধ্যতামূলক নয়।",
                            },
                            {
                                "q": "টাকা পেতে কতক্ষণ লাগে?",
                                "a": "অ্যাডমিন প্রতিটি অনুরোধ নিজে যাচাই করেন, তাই এটি তাৎক্ষণিক নয় — অবস্থা জানতে \"আপনার টাকা তোলার অনুরোধ\" দেখুন, এবং একবার সিদ্ধান্ত হয়ে গেলে তা আর পুনরায় খোলা যায় না।",
                            },
                        ],
                    },
                ],
            },
        ],
    },
    {
        "slug": "profile",
        "icon": "profile",
        "order": 60,
        "title_en": "Profile",
        "title_bn": "প্রোফাইল",
        "summary_en": "Required documents, locked documents after approval, and exactly when you can and cannot edit your profile.",
        "summary_bn": "প্রয়োজনীয় কাগজপত্র, অনুমোদনের পর লক হয়ে যাওয়া কাগজপত্র, এবং ঠিক কখন আপনি প্রোফাইল পরিবর্তন করতে পারবেন বা পারবেন না।",
        "sections": [
            {
                "id": "fields",
                "title_en": "Every profile field, explained",
                "title_bn": "প্রোফাইলের প্রতিটি ঘর, ব্যাখ্যাসহ",
                "intro_en": "These are the fields on your registration/profile form — some are required, some are optional.",
                "intro_bn": "এগুলো আপনার নিবন্ধন/প্রোফাইল ফর্মের ঘর — কিছু বাধ্যতামূলক, কিছু ঐচ্ছিক।",
                "blocks": [
                    {
                        "type": "words",
                        "title_en": "Required fields",
                        "title_bn": "বাধ্যতামূলক ঘর",
                        "items_en": [
                            {"term": "Name", "means": "Your full name, or your shop's name."},
                            {"term": "Email", "means": "Used for login and important notices."},
                            {"term": "Phone", "means": "Used for login and contact."},
                            {"term": "Password", "means": "Keep it private; you can change it from \"Password\" in the menu."},
                            {"term": "Present address", "means": "Where you currently live/operate from."},
                            {"term": "Permanent address", "means": "Your permanent home address."},
                            {"term": "Country / State / City", "means": "Used to locate you — required for every account."},
                        ],
                        "items_bn": [
                            {"term": "নাম", "means": "আপনার পূর্ণ নাম, বা আপনার দোকানের নাম।"},
                            {"term": "ইমেইল", "means": "লগইন ও গুরুত্বপূর্ণ বিজ্ঞপ্তির জন্য ব্যবহৃত হয়।"},
                            {"term": "ফোন", "means": "লগইন ও যোগাযোগের জন্য ব্যবহৃত হয়।"},
                            {"term": "পাসওয়ার্ড", "means": "গোপন রাখুন; মেনুর \"পাসওয়ার্ড\" থেকে পরিবর্তন করতে পারবেন।"},
                            {"term": "বর্তমান ঠিকানা", "means": "আপনি এখন যেখানে থাকেন/কাজ করেন।"},
                            {"term": "স্থায়ী ঠিকানা", "means": "আপনার স্থায়ী বাড়ির ঠিকানা।"},
                            {"term": "দেশ / বিভাগ / শহর", "means": "আপনার অবস্থান নির্ধারণের জন্য — প্রতিটি অ্যাকাউন্টের জন্য আবশ্যক।"},
                        ],
                    },
                    {
                        "type": "words",
                        "title_en": "Optional fields",
                        "title_bn": "ঐচ্ছিক ঘর",
                        "items_en": [
                            {"term": "Thana", "means": "More precise area within your city, if applicable."},
                            {"term": "Profile picture", "means": "A photo of you or your shop logo."},
                            {"term": "Business info", "means": "Extra details about your shop/business, if you have any."},
                        ],
                        "items_bn": [
                            {"term": "থানা", "means": "প্রযোজ্য হলে আপনার শহরের মধ্যে আরও নির্দিষ্ট এলাকা।"},
                            {"term": "প্রোফাইল ছবি", "means": "আপনার বা আপনার দোকানের লোগোর একটি ছবি।"},
                            {"term": "ব্যবসার তথ্য", "means": "থাকলে আপনার দোকান/ব্যবসা সম্পর্কে অতিরিক্ত তথ্য।"},
                        ],
                    },
                ],
            },
            {
                "id": "documents",
                "title_en": "Your documents",
                "title_bn": "আপনার কাগজপত্র",
                "intro_en": "An admin checks your documents before approving your account. Some are required, some are optional.",
                "intro_bn": "আপনার অ্যাকাউন্ট অনুমোদনের আগে অ্যাডমিন আপনার কাগজপত্র যাচাই করেন। কিছু বাধ্যতামূলক, কিছু ঐচ্ছিক।",
                "blocks": [
                    {
                        "type": "points",
                        "title_en": "Document rules",
                        "title_bn": "কাগজপত্রের নিয়ম",
                        "items_en": [
                            "At least one NID (National ID) document is always required — you cannot register, or remove your last NID, without one.",
                            "Birth certificate and certificate documents are optional extras.",
                            "Allowed file types: jpg, jpeg, png, webp, pdf. Maximum 5 MB per file. Maximum 10 files per upload.",
                            "Once your account is Verified, your NID and Birth certificate are locked — you cannot change or remove them yourself. Ask an admin if you need to update them.",
                        ],
                        "items_bn": [
                            "অন্তত একটি NID (জাতীয় পরিচয়পত্র) সবসময় বাধ্যতামূলক — এটি ছাড়া নিবন্ধন করা যাবে না, এবং শেষ NID টি সরানোও যাবে না।",
                            "জন্ম সনদ ও অন্যান্য সনদপত্র ঐচ্ছিক অতিরিক্ত কাগজ।",
                            "অনুমোদিত ফাইল ধরন: jpg, jpeg, png, webp, pdf। প্রতিটি ফাইল সর্বোচ্চ ৫ এমবি। একবারে সর্বোচ্চ ১০টি ফাইল।",
                            "আপনার অ্যাকাউন্ট \"ভেরিফাইড\" হয়ে গেলে, আপনার NID ও জন্ম সনদ লক হয়ে যায় — আপনি নিজে এগুলো পরিবর্তন বা সরাতে পারবেন না। পরিবর্তন দরকার হলে অ্যাডমিনকে জানান।",
                        ],
                    },
                    {
                        "type": "words",
                        "title_en": "Document types you can upload",
                        "title_bn": "যেসব ধরনের কাগজ আপলোড করতে পারবেন",
                        "items_en": [
                            {"term": "NID", "means": "National ID card — required, at least one."},
                            {"term": "Birth certificate", "means": "Optional extra proof of identity."},
                            {"term": "Certificate", "means": "Optional — e.g. a trade license or skill certificate, if you have one."},
                            {"term": "Other", "means": "Anything else that supports your application."},
                        ],
                        "items_bn": [
                            {"term": "NID", "means": "জাতীয় পরিচয়পত্র — আবশ্যক, অন্তত একটি।"},
                            {"term": "জন্ম সনদ", "means": "ঐচ্ছিক অতিরিক্ত পরিচয়ের প্রমাণ।"},
                            {"term": "সনদপত্র", "means": "ঐচ্ছিক — যেমন ট্রেড লাইসেন্স বা দক্ষতার সনদ, থাকলে।"},
                            {"term": "অন্যান্য", "means": "আপনার আবেদনকে সমর্থন করে এমন আরও যেকোনো কাগজ।"},
                        ],
                    },
                ],
            },
            {
                "id": "editing",
                "title_en": "When you can edit your profile",
                "title_bn": "কখন আপনি প্রোফাইল পরিবর্তন করতে পারবেন",
                "intro_en": "Editing your profile follows the same two-switch rule as the Dashboard.",
                "intro_bn": "প্রোফাইল পরিবর্তনও ড্যাশবোর্ডের একই দুই-সুইচ নিয়ম মেনে চলে।",
                "blocks": [
                    {
                        "type": "steps",
                        "title_en": "How to update your profile",
                        "title_bn": "প্রোফাইল হালনাগাদ করার ধাপ",
                        "steps_en": [
                            "Open \"My profile\" from the menu.",
                            "Edit the details that changed.",
                            "Save — some changes may need the admin to check them again.",
                        ],
                        "steps_bn": [
                            "মেনু থেকে \"আমার প্রোফাইল\" খুলুন।",
                            "যা পরিবর্তন করতে চান তা ঠিক করুন।",
                            "সংরক্ষণ করুন — কিছু পরিবর্তনে অ্যাডমিনকে আবার যাচাই করতে হতে পারে।",
                        ],
                    },
                    {
                        "type": "note",
                        "tone": "warn",
                        "text_en": "You CANNOT edit your profile if: your account is Suspended, or you are Verified but your status isn't Active (an admin paused an already-approved account). If your application was Rejected, you CAN still edit and resubmit, even though it's often paired with a locked status.",
                        "text_bn": "আপনি প্রোফাইল পরিবর্তন করতে পারবেন না যদি: আপনার অ্যাকাউন্ট সাসপেন্ডেড হয়, অথবা আপনি ভেরিফাইড হলেও আপনার স্ট্যাটাস অ্যাক্টিভ না হয় (অ্যাডমিন একটি অনুমোদিত অ্যাকাউন্ট থামিয়ে দিয়েছেন)। আপনার আবেদন রিজেক্টেড হলে, আপনি তখনও পরিবর্তন করে আবার জমা দিতে পারবেন, যদিও এটি প্রায়ই লক অবস্থার সাথে থাকে।",
                    },
                    {
                        "type": "steps",
                        "title_en": "If your application was Rejected",
                        "title_bn": "আপনার আবেদন রিজেক্টেড হলে",
                        "steps_en": [
                            "Do not try to sign up again with the same phone or email — it won't work, and isn't needed.",
                            "Log in as usual with your existing phone and password.",
                            "You'll see a \"Resubmit your application\" card — fix whatever the admin flagged, then tap \"Resubmit application\".",
                            "This puts you back at Pending, at the front of the queue for an admin to check again.",
                        ],
                        "steps_bn": [
                            "একই ফোন বা ইমেইল দিয়ে আবার নতুন করে নিবন্ধন করার চেষ্টা করবেন না — এটি কাজ করবে না, এবং এর দরকারও নেই।",
                            "আপনার আগের ফোন ও পাসওয়ার্ড দিয়ে স্বাভাবিকভাবে লগইন করুন।",
                            "আপনি \"আপনার আবেদন আবার জমা দিন\" কার্ড দেখবেন — অ্যাডমিন যা চিহ্নিত করেছেন তা ঠিক করুন, তারপর \"আবেদন আবার জমা দিন\" চাপুন।",
                            "এতে আপনি আবার পেন্ডিং-এ ফিরে যাবেন, অ্যাডমিনের আবার যাচাইয়ের সারির সবার সামনে।",
                        ],
                    },
                    {
                        "type": "words",
                        "title_en": "Login facts worth knowing",
                        "title_bn": "লগইন সম্পর্কে জানা ভালো তথ্য",
                        "items_en": [
                            {"term": "Login method", "means": "Sellers log in with their phone number, not email (admins and buyers use email)."},
                            {"term": "Password rules", "means": "At least 8 characters, not a very common password, and not made up of only numbers."},
                            {"term": "Changing phone/email", "means": "You cannot change your own phone number or email yourself — contact support or an admin."},
                            {"term": "Staying logged in", "means": "You stay logged in automatically. If you're inactive for about 2 weeks, you'll need to log in again."},
                        ],
                        "items_bn": [
                            {"term": "লগইন পদ্ধতি", "means": "বিক্রেতারা ফোন নম্বর দিয়ে লগইন করেন, ইমেইল দিয়ে নয় (অ্যাডমিন ও ক্রেতারা ইমেইল ব্যবহার করেন)।"},
                            {"term": "পাসওয়ার্ডের নিয়ম", "means": "অন্তত ৮ অক্ষর, খুব সাধারণ পাসওয়ার্ড নয়, এবং শুধু সংখ্যা দিয়ে তৈরি নয়।"},
                            {"term": "ফোন/ইমেইল পরিবর্তন", "means": "আপনি নিজে আপনার ফোন নম্বর বা ইমেইল পরিবর্তন করতে পারবেন না — সাপোর্ট বা অ্যাডমিনের সাথে যোগাযোগ করুন।"},
                            {"term": "লগইন থাকা", "means": "আপনি স্বয়ংক্রিয়ভাবে লগইন অবস্থায় থাকবেন। প্রায় ২ সপ্তাহ নিষ্ক্রিয় থাকলে, আপনাকে আবার লগইন করতে হবে।"},
                        ],
                    },
                ],
            },
            {
                "id": "public-profile",
                "title_en": "What buyers see about you",
                "title_bn": "ক্রেতারা আপনার সম্পর্কে কী দেখেন",
                "intro_en": "Once you're Verified and Active, you get a public seller page that any buyer can visit.",
                "intro_bn": "আপনি ভেরিফাইড ও অ্যাক্টিভ হয়ে গেলে, আপনার একটি পাবলিক সেলার পেজ হয়ে যায় যা যেকোনো ক্রেতা দেখতে পারেন।",
                "blocks": [
                    {
                        "type": "points",
                        "title_en": "Shown to buyers",
                        "title_bn": "ক্রেতাদের যা দেখানো হয়",
                        "items_en": [
                            "Your name/photo and the date you joined.",
                            "Your location — just the town, never your home address.",
                            "Your business profile details, if you filled any in (skills, education, experience).",
                            "Only the contact methods you chose to make public (e.g. a public email, WhatsApp, Facebook, WeChat, or Skype) — nothing you didn't choose to share.",
                            "How many products/gigs you have visible.",
                        ],
                        "items_bn": [
                            "আপনার নাম/ছবি এবং যোগদানের তারিখ।",
                            "আপনার অবস্থান — শুধু শহর/এলাকা, কখনো বাড়ির ঠিকানা নয়।",
                            "আপনার ব্যবসার প্রোফাইল তথ্য, যদি দিয়ে থাকেন (দক্ষতা, শিক্ষা, অভিজ্ঞতা)।",
                            "আপনি যেসব যোগাযোগের মাধ্যম পাবলিক করতে বেছে নিয়েছেন শুধু সেগুলোই (যেমন পাবলিক ইমেইল, হোয়াটসঅ্যাপ, ফেসবুক, উইচ্যাট, অথবা স্কাইপ) — আপনি শেয়ার করতে না চাইলে কিছুই দেখানো হয় না।",
                            "আপনার কতগুলো পণ্য/গিগ দৃশ্যমান আছে তার সংখ্যা।",
                        ],
                    },
                    {
                        "type": "note",
                        "tone": "info",
                        "text_en": "Never shown to buyers: your private email/phone, your home address, your ID documents, your wallet balance, or anything about how your application was judged. And if you aren't Verified + Active yet, you have no public seller page at all, and none of your listings show up to buyers — regardless of each listing's own status.",
                        "text_bn": "ক্রেতাদের কখনো দেখানো হয় না: আপনার ব্যক্তিগত ইমেইল/ফোন, বাড়ির ঠিকানা, পরিচয়পত্র, ওয়ালেট ব্যালেন্স, অথবা আপনার আবেদন কীভাবে যাচাই হয়েছে তার কিছু। এবং আপনি যদি এখনো ভেরিফাইড + অ্যাক্টিভ না হন, তাহলে আপনার কোনো পাবলিক সেলার পেজই নেই, এবং আপনার কোনো লিস্টিং ক্রেতাদের কাছে দেখা যায় না — প্রতিটি লিস্টিংয়ের নিজস্ব স্ট্যাটাস যাই হোক না কেন।",
                    },
                ],
            },
        ],
    },
    {
        "slug": "reviews",
        "icon": "reviews",
        "order": 70,
        "title_en": "Reviews",
        "title_bn": "রিভিউ",
        "summary_en": "What buyers can leave, how and when you can reply, and what you cannot do.",
        "summary_bn": "ক্রেতা কী দিতে পারেন, আপনি কীভাবে ও কখন উত্তর দিতে পারবেন, এবং আপনি কী করতে পারবেন না।",
        "sections": [
            {
                "id": "what",
                "title_en": "Reading and replying to reviews",
                "title_bn": "রিভিউ পড়া ও উত্তর দেওয়া",
                "intro_en": "After an order is Delivered or Completed, a buyer may leave a written comment about that one listing from that one order — there is no star rating today, just the written comment.",
                "intro_bn": "অর্ডার \"পৌঁছে গেছে\" বা \"সম্পন্ন\" হওয়ার পর, ক্রেতা সেই অর্ডারের সেই একটি লিস্টিং সম্পর্কে একটি লিখিত মন্তব্য দিতে পারেন — এখন কোনো স্টার রেটিং নেই, শুধু লিখিত মন্তব্য।",
                "blocks": [
                    {
                        "type": "steps",
                        "title_en": "How to reply",
                        "title_bn": "উত্তর দেওয়ার ধাপ",
                        "steps_en": [
                            "Open \"Reviews\" from the menu.",
                            "Find the review you want to answer.",
                            "Tap \"Reply\" and write a polite, helpful response — it goes live immediately, with no waiting for approval.",
                        ],
                        "steps_bn": [
                            "মেনু থেকে \"রিভিউ\" খুলুন।",
                            "যে রিভিউর উত্তর দিতে চান সেটি খুঁজে বের করুন।",
                            "\"উত্তর দিন\" চাপুন এবং নম্র ও সহায়ক উত্তর লিখুন — এটি সাথে সাথে প্রকাশ হয়ে যায়, অনুমোদনের অপেক্ষা করতে হয় না।",
                        ],
                    },
                    {
                        "type": "points",
                        "title_en": "What you can and cannot do",
                        "title_bn": "আপনি কী করতে পারবেন ও পারবেন না",
                        "items_en": [
                            "A buyer can only review once per order per listing — they cannot review the same purchase twice.",
                            "You can reply more than once to the same review if you want to add more.",
                            "You cannot delete or hide a buyer's review, even a bad one — only an admin can remove a review (for example, if it's abusive or fake).",
                        ],
                        "items_bn": [
                            "একজন ক্রেতা একই অর্ডারের একই লিস্টিংয়ে শুধু একবারই রিভিউ দিতে পারেন — একই কেনাকাটার জন্য দ্বিতীয়বার রিভিউ দিতে পারবেন না।",
                            "চাইলে একই রিভিউতে আপনি একাধিকবার উত্তর দিতে পারেন।",
                            "আপনি ক্রেতার রিভিউ, এমনকি খারাপ রিভিউও, মুছতে বা লুকাতে পারবেন না — শুধু অ্যাডমিন একটি রিভিউ সরাতে পারেন (যেমন, এটি অপমানজনক বা ভুয়া হলে)।",
                        ],
                    },
                    {
                        "type": "note",
                        "tone": "info",
                        "text_en": "A calm, helpful reply shows other buyers you take feedback seriously — this matters even more since you cannot remove a review yourself.",
                        "text_bn": "শান্ত ও সহায়ক উত্তর অন্য ক্রেতাদের দেখায় যে আপনি মতামতকে গুরুত্ব দেন — আপনি নিজে রিভিউ সরাতে না পারায় এটি আরও বেশি গুরুত্বপূর্ণ।",
                    },
                ],
            },
        ],
    },
]

GUIDES_BY_SLUG: dict[str, dict] = {guide["slug"]: guide for guide in GUIDES}
