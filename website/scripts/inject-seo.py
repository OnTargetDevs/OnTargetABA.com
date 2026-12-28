"""
Inject schema.org JSON-LD, Open Graph / Twitter meta tags, and visual
breadcrumbs into every HTML page. Idempotent: any prior injected blocks
(marked with auto-generated comments) are stripped before re-injection.

Page types are inferred from filename. Per-page metadata (title, descr,
breadcrumb chain, primary schema type) lives in SEO_PAGES below.

Run from the website/ directory:
    python inject-seo.py
"""
from __future__ import annotations
import html
import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).parent.parent
# SITE is the canonical origin used in canonical links, OG URLs, and JSON-LD
# @id values. Override per environment with SITE_DOMAIN (e.g.
# `SITE_DOMAIN=https://beta.ontargetaba.com python inject-seo.py`) so a beta
# build does not bake production URLs into its canonical tags.
SITE = os.environ.get("SITE_DOMAIN", "https://ontargetaba.com").rstrip("/")
# shortcut: share images load from the live new-site host while ontargetaba.com is still WordPress (404s /assets/); set ASSET_DOMAIN to SITE at the cutover.
ASSET_SITE = os.environ.get("ASSET_DOMAIN", "https://beta.ontargetaba.com").rstrip("/")


def asset_url(url: str) -> str:
    """Point a SITE /assets/ URL at ASSET_SITE; anything else unchanged."""
    return ASSET_SITE + url[len(SITE):] if url.startswith(SITE + "/assets/") else url

# ---------------------------------------------------------------- shared blocks

ORG_LD = {
    "@type": ["MedicalBusiness", "Organization", "LocalBusiness"],
    "@id": f"{SITE}/#organization",
    "name": "On Target ABA",
    "alternateName": "On Target ABA, LLC",
    "legalName": "Target ABA, LLC",
    "url": f"{SITE}/",
    "logo": {
        "@type": "ImageObject",
        "url": f"{SITE}/assets/images/logo-2026.png",
        "width": 734,
        "height": 120,
    },
    "image": f"{SITE}/assets/images/logo-2026.png",
    "telephone": "+1-888-989-5011",
    "description": (
        "Compassionate, evidence-based ABA therapy and autism testing for "
        "children. Quality care, short or no wait times. Serving Cleveland, Columbus, "
        "and the Salt Lake Valley."
    ),
    "slogan": "Quality care, short or no wait times.",
    "foundingDate": "2022",
    "knowsAbout": [
        "Applied Behavior Analysis",
        "Autism Spectrum Disorder",
        "Early Intervention",
        "Autism Diagnosis and Evaluation",
        "Verbal Behavior",
        "Natural Environment Teaching",
        "Functional Behavior Assessment",
        "Discrete Trial Training",
        "Pivotal Response Treatment",
        "Parent Training",
        "Social Skills Training",
    ],
    "medicalSpecialty": ["Behavioral", "Pediatrics"],
    "currenciesAccepted": "USD",
    "paymentAccepted": "Cash, Credit Card, Insurance, Medicaid",
    "areaServed": [
        {"@type": "State", "name": "Utah"},
        {"@type": "State", "name": "Ohio"},
        {"@type": "City", "name": "Salt Lake City"},
        {"@type": "City", "name": "Murray"},
        {"@type": "City", "name": "Cleveland"},
        {"@type": "City", "name": "Mayfield Village"},
        {"@type": "City", "name": "Columbus"},
        {"@type": "City", "name": "Gahanna"},
        {"@type": "City", "name": "Reynoldsburg"},
        {"@type": "City", "name": "East Cleveland"},
    ],
    "department": [
        {
            "@type": "MedicalClinic",
            "@id": f"{SITE}/#clinic-utah",
            "name": "On Target ABA Murray (Salt Lake Valley)",
            "url": f"{SITE}/murray-utah",
            "telephone": "+1-385-550-3500",
            "image": f"{SITE}/assets/images/logo-2026.png",
            "openingHours": "Mo-Fr 09:00-17:00",
            "address": {
                "@type": "PostalAddress",
                "streetAddress": "5444 South Green Street",
                "addressLocality": "Murray",
                "addressRegion": "UT",
                "postalCode": "84123",
                "addressCountry": "US",
            },
            "geo": {"@type": "GeoCoordinates", "latitude": 40.6510, "longitude": -111.8889},
            "medicalSpecialty": "Behavioral",
            "areaServed": [
                "Salt Lake City", "Murray", "West Jordan", "Sandy", "South Jordan",
                "Draper", "Midvale", "Cottonwood Heights", "Holladay", "Taylorsville",
            ],
        },
        {
            "@type": "MedicalClinic",
            "@id": f"{SITE}/#clinic-cleveland",
            "name": "On Target ABA Mayfield Village (Cleveland)",
            "url": f"{SITE}/mayfield-ohio",
            "telephone": "+1-216-343-1198",
            "image": f"{SITE}/assets/images/logo-2026.png",
            "openingHours": "Mo-Fr 08:00-17:00",
            "address": {
                "@type": "PostalAddress",
                "streetAddress": "767 Beta Dr, Suite C",
                "addressLocality": "Mayfield Village",
                "addressRegion": "OH",
                "postalCode": "44143",
                "addressCountry": "US",
            },
            "geo": {"@type": "GeoCoordinates", "latitude": 41.5187, "longitude": -81.4413},
            "medicalSpecialty": "Behavioral",
            "areaServed": ["Cleveland", "Akron", "Mayfield Village", "Mayfield Heights", "Cleveland Heights"],
        },
        {
            "@type": "MedicalClinic",
            "@id": f"{SITE}/#clinic-ridgepark",
            "name": "On Target ABA Brooklyn (Ridge Park)",
            "url": f"{SITE}/brooklyn-ohio",
            "telephone": "+1-216-343-1198",
            "image": f"{SITE}/assets/images/logo-2026.png",
            "openingHours": "Mo-Fr 09:00-17:00",
            "address": {
                "@type": "PostalAddress",
                "streetAddress": "7575 Northcliff Ave, Suite 105",
                "addressLocality": "Brooklyn",
                "addressRegion": "OH",
                "postalCode": "44144",
                "addressCountry": "US",
            },
            "geo": {"@type": "GeoCoordinates", "latitude": 41.4248, "longitude": -81.7400},
            "medicalSpecialty": "Behavioral",
            "areaServed": ["Brooklyn", "Parma", "Old Brooklyn", "Cleveland"],
        },
        {
            "@type": "MedicalClinic",
            "@id": f"{SITE}/#clinic-airport-schoolage",
            "name": "On Target ABA Airport School Age (Columbus)",
            "url": f"{SITE}/gahanna-ohio",
            "telephone": "+1-380-333-3237",
            "image": f"{SITE}/assets/images/logo-2026.png",
            "openingHours": "Mo-Fr 08:00-17:00",
            "address": {
                "@type": "PostalAddress",
                "streetAddress": "2760 Airport Dr, Suite 110",
                "addressLocality": "Columbus",
                "addressRegion": "OH",
                "postalCode": "43219",
                "addressCountry": "US",
            },
            "geo": {"@type": "GeoCoordinates", "latitude": 39.9939, "longitude": -82.8859},
            "medicalSpecialty": "Behavioral",
            "areaServed": ["Columbus", "Gahanna", "Franklin County", "Delaware County"],
        },
        {
            "@type": "MedicalClinic",
            "@id": f"{SITE}/#clinic-airport-earlylearners",
            "name": "On Target ABA Airport Early Learners (Columbus)",
            "url": f"{SITE}/gahanna-ohio",
            "telephone": "+1-614-681-1030",
            "image": f"{SITE}/assets/images/logo-2026.png",
            "openingHours": "Mo-Fr 09:00-17:00",
            "address": {
                "@type": "PostalAddress",
                "streetAddress": "2740 Airport Dr, Suite 240",
                "addressLocality": "Columbus",
                "addressRegion": "OH",
                "postalCode": "43219",
                "addressCountry": "US",
            },
            "geo": {"@type": "GeoCoordinates", "latitude": 39.9939, "longitude": -82.8859},
            "medicalSpecialty": "Behavioral",
            "areaServed": ["Columbus", "Gahanna", "Franklin County"],
        },
        {
            "@type": "MedicalClinic",
            "@id": f"{SITE}/#clinic-reynoldsburg",
            "name": "On Target ABA Reynoldsburg (Columbus)",
            "url": f"{SITE}/reynoldsburg-ohio",
            "telephone": "+1-614-681-1030",
            "image": f"{SITE}/assets/images/logo-2026.png",
            "openingHours": "Mo-Fr 08:00-17:00",
            "address": {
                "@type": "PostalAddress",
                "streetAddress": "4707 Hilton Corporate Dr",
                "addressLocality": "Columbus",
                "addressRegion": "OH",
                "postalCode": "43232",
                "addressCountry": "US",
            },
            "geo": {"@type": "GeoCoordinates", "latitude": 39.9352, "longitude": -82.8705},
            "medicalSpecialty": "Behavioral",
            "areaServed": ["Reynoldsburg", "Columbus", "Franklin County"],
        },
        {
            "@type": "MedicalClinic",
            "@id": f"{SITE}/#clinic-nelapark",
            "name": "On Target ABA Nela Park (Cleveland)",
            "url": f"{SITE}/cleveland",
            "telephone": "+1-216-343-1198",
            "image": f"{SITE}/assets/images/logo-2026.png",
            "openingHours": "Mo-Fr 08:00-17:00",
            "address": {
                "@type": "PostalAddress",
                "streetAddress": "1975 Noble Rd, Bldg 329",
                "addressLocality": "East Cleveland",
                "addressRegion": "OH",
                "postalCode": "44112",
                "addressCountry": "US",
            },
            "geo": {"@type": "GeoCoordinates", "latitude": 41.5431, "longitude": -81.5676},
            "medicalSpecialty": "Behavioral",
            "areaServed": ["Cleveland", "East Cleveland", "Cleveland Heights", "Akron"],
        },
    ],
    "contactPoint": [
        {
            "@type": "ContactPoint",
            "telephone": "+1-888-989-5011",
            "contactType": "customer service",
            "availableLanguage": "English",
            "areaServed": "US",
        },
        {
            "@type": "ContactPoint",
            "telephone": "+1-385-550-3500",
            "contactType": "Utah Clinic",
            "areaServed": "UT",
        },
        {
            "@type": "ContactPoint",
            "telephone": "+1-216-343-1198",
            "contactType": "Cleveland Clinic",
            "areaServed": "OH",
        },
        {
            "@type": "ContactPoint",
            "telephone": "+1-614-681-1030",
            "contactType": "Columbus Clinic",
            "areaServed": "OH",
        },
        {
            "@type": "ContactPoint",
            "telephone": "+1-380-333-3237",
            "contactType": "Columbus Airport School Age Clinic",
            "areaServed": "OH",
        },
    ],
    "makesOffer": [
        {"@type": "Offer", "name": "Center-Based ABA Therapy", "url": f"{SITE}/center-based-aba-therapy"},
        {"@type": "Offer", "name": "In-Home ABA Therapy", "url": f"{SITE}/in-home-aba-therapy"},
        {"@type": "Offer", "name": "Early Intervention Autism Program", "url": f"{SITE}/early-intervention-autism-program"},
        {"@type": "Offer", "name": "Autism Testing and Evaluations", "url": f"{SITE}/autism-testing"},
    ],
    "sameAs": [
        "https://www.facebook.com/ontargetaba",
        "https://www.instagram.com/ontargetaba",
        "https://www.linkedin.com/company/ontargetaba/",
    ],
}

WEBSITE_LD = {
    "@type": "WebSite",
    "@id": f"{SITE}/#website",
    "url": f"{SITE}/",
    "name": "On Target ABA",
    "description": "ABA therapy and autism testing for children. Quality care, short or no wait times.",
    "publisher": {"@id": f"{SITE}/#organization"},
    "inLanguage": "en-US",
    "potentialAction": [{
        "@type": "SearchAction",
        "target": {
            "@type": "EntryPoint",
            "urlTemplate": f"{SITE}/?s={{search_term_string}}",
        },
        "query-input": "required name=search_term_string",
    }],
}

# --------------------------------------------------------- per-page registry

# Each entry: filename -> dict
#   title:    page title (for <title>, og:title, schema)
#   desc:     meta description (for <meta name=description>, og:description)
#   crumbs:   list of (label, slug_or_None_for_current)
#   primary:  optional extra JSON-LD node specific to this page (Service, FAQPage,
#             MedicalProcedure, ContactPage, etc.)
#   image:    OG/Twitter share image (defaults to logo)
#
# `None` slug in a crumb tuple means "this is the current page" (no link).
SEO_PAGES = {
    "index.html": {
        "title": "ABA Therapy &amp; Autism Testing | On Target ABA",
        "desc": "ABA therapy and autism evaluations for children in Cleveland, Columbus and the Salt Lake Valley. Short or no wait times, most insurance accepted.",
        "keywords": "ABA therapy, autism testing, applied behavior analysis, autism evaluation Salt Lake City, ABA therapy Cleveland, ABA therapy Columbus, BCBA, early intervention, autism diagnosis Utah",
        "crumbs": [("Home", None)],
        "primary_type": "WebPage",
    },
    "about.html": {
        "title": "About Us — Our Mission &amp; Clinical Team | On Target ABA",
        "desc": "Learn about On Target ABA: our mission, family-focused approach to ABA therapy, and the BCBA-led clinical team behind every child's program.",
        "keywords": "On Target ABA about, BCBA-led ABA team, ABA clinic mission, family-focused autism therapy",
        "crumbs": [("Home", "index.html"), ("About", None)],
        "primary_type": "AboutPage",
    },
    "our-process.html": {
        "title": "Our Process — How ABA Therapy Starts &amp; Progresses at On Target ABA",
        "desc": "From intake to first session, without the long wait. Walk through our compassionate, step-by-step ABA therapy process for families.",
        "keywords": "ABA intake process, how to start ABA therapy, ABA therapy steps, On Target ABA process",
        "crumbs": [("Home", "index.html"), ("About", "about.html"), ("Our Process", None)],
        "primary_type": "WebPage",
    },
    "clinical-philosophy.html": {
        "title": "Our Clinical Philosophy — What ABA Looks Like at On Target",
        "desc": "Play-based, family-centered ABA from a BCBA-led team. How we differ from compliance-training ABA and what that means for your child's care.",
        "keywords": "On Target ABA philosophy, play-based ABA, naturalistic ABA, family-centered ABA, BCBA-led ABA approach",
        "crumbs": [("Home", "index.html"), ("About", "about.html"), ("Clinical Philosophy", None)],
        "primary_type": "AboutPage",
    },
    "meet-the-team.html": {
        "title": "Meet the On Target ABA Team — Directors &amp; Clinical Leaders",
        "desc": "The clinicians and directors behind On Target ABA: regional clinical directors in Utah and Ohio, and the clinical and center directors at every clinic.",
        "keywords": "On Target ABA team, BCBA clinical leadership, ABA team Utah Ohio, autism therapy clinical directors, meet the team On Target ABA",
        "crumbs": [("Home", "index.html"), ("About", "about.html"), ("Meet the Team", None)],
        "primary_type": "AboutPage",
    },
    "gallery.html": {
        "title": "Gallery: Real Photos From Our ABA Centers | On Target ABA",
        "desc": "Real photos from inside On Target ABA centers: the play gym, therapy rooms, reception and family lobby at our Beta Drive center in Mayfield Village, Ohio.",
        "keywords": "On Target ABA center photos, ABA center Mayfield Village, ABA clinic Cleveland photos, autism therapy center gallery",
        "crumbs": [("Home", "index.html"), ("About", "about.html"), ("Gallery", None)],
        "primary_type": "CollectionPage",
    },
    "our-services.html": {
        "title": "ABA Therapy Programs &amp; Services | On Target ABA",
        "desc": "Center-based, in-home, school-based, and daycare-based ABA therapy. Early intervention and autism testing — all evidence-based, all family-focused.",
        "keywords": "ABA therapy services, center-based ABA, in-home ABA, school-based ABA, autism programs Ohio Utah",
        "crumbs": [("Home", "index.html"), ("Services", None)],
        "primary_type": "Service",
    },
    "center-based-aba-therapy.html": {
        "title": "Center-Based ABA Therapy — Structured, Engaging Sessions",
        "desc": "Center-based ABA therapy in dedicated, kid-friendly clinics. Small ratios, structured sessions, real progress.",
        "keywords": "center-based ABA, ABA clinic, autism clinic Cleveland Columbus Utah, 1-on-1 ABA therapy",
        "crumbs": [("Home", "index.html"), ("Services", "our-services.html"), ("Center-Based ABA", None)],
        "primary_type": "Service",
    },
    "in-home-aba-therapy.html": {
        "title": "In-Home ABA Therapy | On Target ABA",
        "desc": "In-home ABA therapy in Ohio, in your home where life happens. Real-life skills with parent coaching built in.",
        "keywords": "in-home ABA therapy, school-based ABA, in-home autism therapy, parent training ABA",
        "crumbs": [("Home", "index.html"), ("Services", "our-services.html"), ("In-Home ABA", None)],
        "primary_type": "Service",
    },
    "early-intervention-autism-program.html": {
        "title": "Early Intervention Autism Program — The Earlier, the Better",
        "desc": "Our specialized early intervention day program for children ages 2 to 7. The earlier your child starts, the more time there is to learn and grow.",
        "keywords": "early intervention autism, autism day program, early ABA therapy, toddler autism therapy",
        "crumbs": [("Home", "index.html"), ("Services", "our-services.html"), ("Early Intervention", None)],
        "primary_type": "Service",
    },
    "autism-testing.html": {
        "title": "Autism Testing in Ohio &amp; Utah | On Target ABA",
        "desc": "Autism evaluations for toddlers and kids ages 2 to 7 in Cleveland, Columbus and Salt Lake City. Most families pay $0 through insurance. No wait, or a short one at busy times.",
        "keywords": "autism testing Cleveland, autism testing Columbus, autism testing Salt Lake City, autism evaluation Ohio, autism evaluation Utah, autism diagnosis Murray, fast autism testing",
        "crumbs": [("Home", "index.html"), ("Services", "our-services.html"), ("Autism Testing", None)],
        "primary_type": "MedicalProcedure",
    },
    "murray-utah.html": {
        "title": "ABA Therapy in Murray, Utah — On Target ABA Salt Lake Valley",
        "desc": "Center-based ABA therapy plus autism testing in Murray, Utah. Serving the Salt Lake Valley.",
        "keywords": "ABA therapy Murray UT, ABA therapy Salt Lake City, autism clinic Utah, autism services Murray",
        "crumbs": [("Home", "index.html"), ("Locations", "locations.html"), ("Murray, Utah", None)],
        "primary_type": "LocalLocation",
        "clinics": ["clinic-utah"],
    },
    "mayfield-ohio.html": {
        "title": "ABA Therapy in Mayfield Village (Cleveland), Ohio | On Target ABA",
        "desc": "Center-based and in-home ABA therapy plus autism testing at our expanded Mayfield clinic. Serving Greater Cleveland and Akron.",
        "keywords": "ABA therapy Cleveland OH, ABA therapy Mayfield, autism clinic Cleveland, autism services Akron Ohio",
        "crumbs": [("Home", "index.html"), ("Locations", "locations.html"), ("Mayfield, Ohio", None)],
        "primary_type": "LocalLocation",
        "clinics": ["clinic-cleveland"],
    },
    "brooklyn-ohio.html": {
        "title": "ABA Therapy in Brooklyn, OH | On Target ABA",
        "desc": "Center-based and in-home ABA therapy plus autism evaluations at our new Brooklyn center near Ridge Park Square, serving Brooklyn, Parma and Cleveland's west side. Now open.",
        "keywords": "ABA therapy Brooklyn OH, ABA therapy Cleveland west side, autism evaluation Brooklyn Ohio, ABA therapy Parma",
        "crumbs": [("Home", "index.html"), ("Locations", "locations.html"), ("Brooklyn (Ridge Park)", None)],
        "primary_type": "LocalLocation",
        "clinics": ["clinic-ridgepark"],
    },
    "gahanna-ohio.html": {
        "title": "ABA Therapy in Gahanna, Ohio | On Target ABA",
        "desc": "On Target ABA's two Columbus Airport centers offer center-based and in-home ABA therapy for Gahanna and east Columbus families. Most insurance accepted, including many Medicaid plans.",
        "keywords": "ABA therapy Gahanna OH, ABA therapy Columbus, autism clinic east Columbus, ABA New Albany Westerville",
        "crumbs": [("Home", "index.html"), ("Locations", "locations.html"), ("Gahanna, Ohio", None)],
        "primary_type": "LocalLocation",
        "clinics": ["clinic-airport-schoolage", "clinic-airport-earlylearners"],
    },
    "reynoldsburg-ohio.html": {
        "title": "ABA Therapy in Reynoldsburg &amp; East Columbus, Ohio &mdash; On Target ABA",
        "desc": "Center-based and in-home ABA therapy plus autism testing at our new Reynoldsburg center, serving east Columbus.",
        "keywords": "ABA therapy Reynoldsburg OH, ABA therapy east Columbus, autism clinic east Columbus, ABA Franklin County",
        "crumbs": [("Home", "index.html"), ("Locations", "locations.html"), ("Reynoldsburg, Ohio", None)],
        "primary_type": "LocalLocation",
        "clinics": ["clinic-reynoldsburg"],
    },
    "locations.html": {
        "title": "Our Locations — ABA Therapy Clinics in Utah &amp; Ohio",
        "desc": "Six On Target ABA centers in Cleveland and Columbus, Ohio, and Murray, Utah, near Salt Lake City. Addresses, phones and hours for center-based and in-home ABA.",
        "keywords": "ABA therapy locations, autism clinic Ohio Utah, ABA Cleveland Columbus Murray",
        "crumbs": [("Home", "index.html"), ("Locations", None)],
        "primary_type": "WebPage",
        "clinics": ["clinic-utah", "clinic-cleveland", "clinic-nelapark", "clinic-ridgepark", "clinic-airport-schoolage", "clinic-airport-earlylearners", "clinic-reynoldsburg"],
    },
    "insurance.html": {
        "title": "Insurance &amp; Coverage — On Target ABA Accepts Most Major Plans",
        "desc": "We accept most major insurance, including Medicaid. Our team verifies your benefits so you know exactly what to expect.",
        "keywords": "ABA therapy insurance, autism insurance coverage, Medicaid ABA, Molina Medicaid ABA, Ambetter ABA, Buckeye ABA",
        "crumbs": [("Home", "index.html"), ("Insurance", None)],
        "primary_type": "WebPage",
    },
    "faqs.html": {
        "title": "FAQs — Common Questions About ABA Therapy &amp; Autism",
        "desc": "Answers to the most common parent questions about ABA therapy, autism diagnosis, insurance, scheduling, and getting started.",
        "keywords": "ABA therapy FAQ, autism therapy questions, ABA insurance questions, when to start ABA",
        "crumbs": [("Home", "index.html"), ("FAQs", None)],
        "primary_type": "FAQPage",
    },
    "careers.html": {
        "title": "Careers at On Target ABA — Join Our Team",
        "desc": "Join On Target ABA. Open BCBA and RBT roles. Family-focused culture, flexible scheduling, real impact.",
        "keywords": "BCBA jobs, RBT jobs, ABA careers, autism therapist jobs Ohio Utah",
        "crumbs": [("Home", "index.html"), ("Careers", None)],
        "primary_type": "WebPage",
    },
    "become-an-rbt.html": {
        "title": "Become an RBT at On Target ABA — Training &amp; Hiring",
        "desc": "How to become a Registered Behavior Technician (RBT) at On Target ABA. We provide the 40-hour training, mentor you through the exam, and hire in Utah and Ohio.",
        "keywords": "become an RBT, RBT training, RBT jobs Utah Ohio, behavior technician training, BCBA pathway",
        "crumbs": [("Home", "index.html"), ("Careers", "careers.html"), ("Become an RBT", None)],
        "primary_type": "WebPage",
    },
    "why-work-at-on-target-aba.html": {
        "title": "Why Work at On Target ABA — A BCBA-Led Team",
        "desc": "Lower caseloads, real BCBA mentorship, and a clear growth path from RBT to BCBA. What it's actually like to work at On Target ABA.",
        "keywords": "why work at On Target ABA, ABA company culture, BCBA mentorship, RBT growth pathway",
        "crumbs": [("Home", "index.html"), ("Careers", "careers.html"), ("Why Work Here", None)],
        "primary_type": "WebPage",
    },
    "rbt-jobs.html": {
        "title": "RBT Jobs in Ohio &amp; Utah | On Target ABA",
        "desc": "Start your RBT career at On Target ABA. No experience needed: we'll train you and help you get certified. RBT jobs across Ohio and Utah. Apply today!",
        "keywords": "RBT jobs, RBT jobs Ohio, RBT jobs Utah, registered behavior technician jobs, ABA therapist jobs",
        "crumbs": [("Home", "index.html"), ("Careers", "careers.html"), ("RBT Jobs", None)],
        "primary_type": "WebPage",
    },
    "bcba-jobs.html": {
        "title": "BCBA Jobs in Ohio &amp; Utah | On Target ABA",
        "desc": "Explore BCBA jobs at On Target ABA. Enjoy good pay, low caseloads and a supportive team that puts the kids first. Hiring across Ohio and Utah. Apply today!",
        "keywords": "BCBA jobs, BCBA jobs Ohio, BCBA jobs Utah, board certified behavior analyst jobs, ABA careers",
        "crumbs": [("Home", "index.html"), ("Careers", "careers.html"), ("BCBA Jobs", None)],
        "primary_type": "WebPage",
    },
    "contact.html": {
        "title": "Contact On Target ABA — We'd Love to Hear From You",
        "desc": "Contact On Target ABA for ABA therapy and autism testing. Call (888) 989-5011 or message our friendly team.",
        "keywords": "contact On Target ABA, ABA therapy contact, autism therapy phone",
        "crumbs": [("Home", "index.html"), ("Contact", None)],
        "primary_type": "ContactPage",
    },
    "pre-intake-form.html": {
        "title": "Pre-Intake Form — Start Your ABA Therapy Journey",
        "desc": "Start your child's care at On Target ABA. A short pre-intake form for ABA therapy and autism evaluations in Ohio and Utah. We check your benefits for you.",
        "keywords": "ABA intake form, autism therapy intake, get started ABA",
        "crumbs": [("Home", "index.html"), ("Contact", "contact.html"), ("Pre-Intake Form", None)],
        "primary_type": "WebPage",
    },
    "aba-therapy-guide.html": {
        "title": "Everything You Need to Know About ABA Therapy — A Parent's Guide",
        "desc": "A complete, parent-friendly guide to ABA therapy: what it is, how it works, what to expect, and how to get started.",
        "keywords": "ABA therapy guide, what is ABA, ABA therapy explained, parent guide to ABA, applied behavior analysis basics",
        "crumbs": [("Home", "index.html"), ("Resources", None), ("ABA Therapy Guide", None)],
        "primary_type": "Article",
    },
    "blog.html": {
        "title": "On Target ABA Blog — ABA Therapy &amp; Autism Resources for Families",
        "desc": "Articles, guides, and resources from On Target ABA's clinical team. Practical advice for parents and caregivers.",
        "keywords": "ABA therapy blog, autism resources, parent guides autism, BCBA articles, ABA tips",
        "crumbs": [("Home", "index.html"), ("Blog", None)],
        "primary_type": "Blog",
    },
    "job-application.html": {
        "title": "Job Application — On Target ABA Careers",
        "desc": "Apply for a position at On Target ABA. BCBA and RBT openings.",
        "keywords": "ABA job application, BCBA application Ohio Utah",
        "crumbs": [("Home", "index.html"), ("Careers", "careers.html"), ("Job Application", None)],
        "primary_type": "WebPage",
    },
    "employment-application.html": {
        "title": "Employment Application — On Target ABA",
        "desc": "Complete the On Target ABA employment application: credentials, history, and references.",
        "keywords": "ABA employment application, autism therapist application",
        "crumbs": [("Home", "index.html"), ("Careers", "careers.html"), ("Employment Application", None)],
        "primary_type": "WebPage",
    },
    "thank-you.html": {
        "title": "Thank You — We'll Be in Touch",
        "desc": "Thanks for reaching out to On Target ABA. We'll be in touch shortly.",
        "keywords": "thank you On Target ABA",
        "crumbs": [("Home", "index.html"), ("Thank You", None)],
        "primary_type": "WebPage",
        "noindex": True,
    },
    "thank-you-confirmation.html": {
        "title": "Thank You — Submission Confirmed",
        "desc": "Your submission was received. A member of our team will reach out soon.",
        "keywords": "thank you confirmation On Target ABA",
        "crumbs": [("Home", "index.html"), ("Thank You", None)],
        "primary_type": "WebPage",
        "noindex": True,
    },
    "privacy-policy.html": {
        "title": "Privacy Policy — On Target ABA",
        "desc": "Read the On Target ABA privacy policy.",
        "keywords": "On Target ABA privacy policy",
        "crumbs": [("Home", "index.html"), ("Legal", None), ("Privacy Policy", None)],
        "primary_type": "WebPage",
    },
    "terms-of-service.html": {
        "title": "Terms of Service — On Target ABA",
        "desc": "Read the On Target ABA terms of service.",
        "keywords": "On Target ABA terms of service",
        "crumbs": [("Home", "index.html"), ("Legal", None), ("Terms of Service", None)],
        "primary_type": "WebPage",
    },
    "cookie-consent.html": {
        "title": "Cookie &amp; Privacy Preferences — On Target ABA",
        "desc": "Manage your cookie preferences for ontargetaba.com.",
        "keywords": "On Target ABA cookies",
        "crumbs": [("Home", "index.html"), ("Legal", None), ("Cookies", None)],
        "primary_type": "WebPage",
    },
    "disclaimer.html": {
        "title": "Disclaimer — On Target ABA",
        "desc": "Read the On Target ABA disclaimer.",
        "keywords": "On Target ABA disclaimer",
        "crumbs": [("Home", "index.html"), ("Legal", None), ("Disclaimer", None)],
        "primary_type": "WebPage",
    },
    "icon-attribution.html": {
        "title": "Icon &amp; Image Credits — On Target ABA",
        "desc": "Attributions for icons and images used across ontargetaba.com.",
        "keywords": "icon attribution credits",
        "crumbs": [("Home", "index.html"), ("Legal", None), ("Icon Attribution", None)],
        "primary_type": "WebPage",
    },
    "notice-of-privacy-practices.html": {
        "title": "Notice of Privacy Practices | On Target ABA",
        "desc": "How On Target ABA may use and disclose protected health information, your rights, and how to contact our Privacy Officer.",
        "keywords": "On Target ABA notice of privacy practices, HIPAA notice",
        "crumbs": [("Home", "index.html"), ("Legal", None), ("Notice of Privacy Practices", None)],
        "primary_type": "WebPage",
    },
    "nondiscrimination-notice.html": {
        "title": "Nondiscrimination Notice | On Target ABA",
        "desc": "On Target ABA's notice of nondiscrimination, free language assistance and auxiliary aids, and how to file a grievance.",
        "keywords": "On Target ABA nondiscrimination notice, language assistance",
        "crumbs": [("Home", "index.html"), ("Legal", None), ("Nondiscrimination Notice", None)],
        "primary_type": "WebPage",
    },
    "school-based-aba-therapy.html": {
        "title": "School-Based ABA Therapy in Ohio | On Target ABA",
        "desc": "School-based ABA therapy in Ohio. An On Target therapist works beside your child at school, with your child's teachers and IEP team. Ages 2 to 14.",
        "keywords": "school-based ABA therapy Ohio, ABA therapy in schools, IEP ABA, daycare ABA Ohio",
        "crumbs": [("Home", "index.html"), ("Services", "our-services.html"), ("School-Based ABA", None)],
        "primary_type": "Service",
    },
    "salt-lake-city.html": {
        "title": 'ABA Therapy in Salt Lake City — On Target ABA',
        "desc": 'ABA therapy and autism testing serving Salt Lake City, Sandy, West Jordan, South Jordan, Draper, and the Salt Lake Valley. Family-focused care from our Murray clinic.',
        "keywords": "",
        "crumbs": [("Home", "index.html"), ("Locations", "locations.html"), ("Salt Lake City", None)],
        "primary_type": "WebPage",
        "clinics": ["clinic-utah"],
    },
    "cleveland.html": {
        "title": 'ABA Therapy in Cleveland — On Target ABA',
        "desc": 'ABA therapy and autism testing serving Greater Cleveland: Beachwood, Cleveland Heights, Pepper Pike, Lyndhurst, and more from our Mayfield clinic.',
        "keywords": "",
        "crumbs": [("Home", "index.html"), ("Locations", "locations.html"), ("Cleveland", None)],
        "primary_type": "WebPage",
        "clinics": ["clinic-cleveland", "clinic-nelapark", "clinic-ridgepark"],
    },
    "columbus.html": {
        "title": 'ABA Therapy in Columbus, Ohio | 3 Centers | On Target ABA',
        "desc": 'ABA therapy and autism testing in Columbus, with centers on Airport Dr and in Reynoldsburg serving Westerville, Bexley, Dublin, Upper Arlington, and beyond.',
        "keywords": "",
        "crumbs": [("Home", "index.html"), ("Locations", "locations.html"), ("Columbus", None)],
        "primary_type": "WebPage",
        "clinics": ["clinic-airport-schoolage", "clinic-airport-earlylearners", "clinic-reynoldsburg"],
    },
    "insurance-aetna.html": {
        "title": 'Aetna ABA Therapy in Ohio and Utah | On Target ABA',
        "desc": 'On Target ABA accepts Aetna in Ohio and Utah. We call Aetna, check what your plan covers for ABA therapy, and handle the paperwork.',
        "keywords": "",
        "crumbs": [("Home", "index.html"), ("Insurance", "insurance.html"), ("Aetna", None)],
        "primary_type": "WebPage",
    },
    "insurance-anthem.html": {
        "title": 'Anthem Insurance and ABA Therapy | On Target ABA',
        "desc": "Have an Anthem plan? Call our intake team and we will check your child's coverage for ABA therapy.",
        "keywords": "",
        "crumbs": [("Home", "index.html"), ("Insurance", "insurance.html"), ("Anthem", None)],
        "primary_type": "WebPage",
    },
    "insurance-united-healthcare.html": {
        "title": 'UnitedHealthcare Insurance and ABA Therapy | On Target ABA',
        "desc": "Have a UnitedHealthcare plan? Call our intake team and we will check your child's coverage for ABA therapy.",
        "keywords": "",
        "crumbs": [("Home", "index.html"), ("Insurance", "insurance.html"), ("UnitedHealthcare", None)],
        "primary_type": "WebPage",
    },
    "insurance-medicaid-utah.html": {
        "title": 'Utah Medicaid ABA Therapy: How to Qualify and Get Started — On Target ABA',
        "desc": 'We accept Utah Medicaid and Utah CHIP for ABA therapy at our Murray center. We check your benefits, offer autism testing, and handle prior authorization.',
        "keywords": "",
        "crumbs": [("Home", "index.html"), ("Insurance", "insurance.html"), ("Utah Medicaid", None)],
        "primary_type": "WebPage",
    },
    "insurance-medicaid-ohio.html": {
        "title": 'Ohio Medicaid ABA Therapy Coverage — On Target ABA',
        "desc": 'We accept Buckeye, Molina Medicaid and Humana Medicaid for ABA therapy. Call our intake team and we will check your plan.',
        "keywords": "",
        "crumbs": [("Home", "index.html"), ("Insurance", "insurance.html"), ("Ohio Medicaid", None)],
        "primary_type": "WebPage",
    },
    "autism-scholarship-program-ohio.html": {
        "title": 'Ohio Autism Scholarship Program: Funding ABA Therapy — On Target ABA',
        "desc": "Ohio's Autism Scholarship sends your child's school funding to the provider you choose. On Target ABA is an approved provider in Columbus and Mayfield (Cleveland). Eligibility, documents, how to start.",
        "keywords": "",
        "crumbs": [("Home", "index.html"), ("Insurance", "insurance.html"), ("Ohio Autism Scholarship", None)],
        "primary_type": "WebPage",
    },
    "signs-of-autism-in-toddlers.html": {
        "title": 'Early Signs of Autism in Toddlers: A Parent Guide — On Target ABA',
        "desc": 'Real red flags of autism by age (12mo, 18mo, 24mo, 36mo): joint attention, name response, language, sensory differences. What to do next.',
        "keywords": "",
        "crumbs": [("Home", "index.html"), ("Resources", None), ("Signs of Autism in Toddlers", None)],
        "primary_type": "Article",
    },
    "signs-of-autism-in-girls.html": {
        "title": 'Signs of Autism in Girls: The Often-Missed Diagnosis — On Target ABA',
        "desc": 'Girls present autism differently than boys: masking, social mimicry, intense interests. Why girls are often diagnosed late and what to watch for.',
        "keywords": "",
        "crumbs": [("Home", "index.html"), ("Resources", None), ("Signs of Autism in Girls", None)],
        "primary_type": "Article",
    },
    "late-autism-diagnosis.html": {
        "title": 'Adult and Late Autism Diagnosis: What to Know — On Target ABA',
        "desc": 'Autism diagnosis in adolescents and adults: what it looks like, the evaluation process, and what comes next after a late diagnosis.',
        "keywords": "",
        "crumbs": [("Home", "index.html"), ("Resources", None), ("Late Autism Diagnosis", None)],
        "primary_type": "Article",
    },
    "aba-vs-speech-therapy.html": {
        "title": 'ABA vs Speech Therapy: Which Does My Child Need? — On Target ABA',
        "desc": 'What ABA and speech therapy each address, when both help, and how we coordinate. A clear comparison for parents choosing services.',
        "keywords": "",
        "crumbs": [("Home", "index.html"), ("Resources", None), ("ABA vs Speech Therapy", None)],
        "primary_type": "Article",
    },
    "aba-glossary.html": {
        "title": "ABA Glossary: Plain-English ABA and Autism Terms | On Target ABA",
        "desc": "Plain-English meanings of the ABA therapy and autism terms parents hear most, from BCBA and RBT to DTT, FCT, IEP and stimming, with links to read more.",
        "keywords": "",
        "crumbs": [("Home", "index.html"), ("Resources", None), ("ABA Glossary", None)],
        "primary_type": "WebPage",
    },
    "aba-vs-occupational-therapy.html": {
        "title": 'ABA vs Occupational Therapy: How They Work Together — On Target ABA',
        "desc": 'ABA addresses behavior and communication; OT covers sensory, motor, and daily living. Most kids benefit from both. How we coordinate.',
        "keywords": "",
        "crumbs": [("Home", "index.html"), ("Resources", None), ("ABA vs Occupational Therapy", None)],
        "primary_type": "Article",
    },
    "cost-of-autism-evaluation.html": {
        "title": 'How Much Does an Autism Evaluation Cost? — On Target ABA',
        "desc": 'Most families pay $0 through insurance. Without insurance, typical costs run $2,000-$4,000. Our process: free benefits check, short or no wait times.',
        "keywords": "",
        "crumbs": [("Home", "index.html"), ("Autism Testing", "autism-testing.html"), ("Cost of Autism Evaluation", None)],
        "primary_type": "Article",
    },
    "how-long-does-aba-therapy-take.html": {
        "title": 'How Long Does ABA Therapy Take? Hours, Months and Milestones — On Target ABA',
        "desc": 'Comprehensive vs focused ABA, weekly hours (10-40), typical duration (1-3 years), and how progress is measured. A clear timeline for parents.',
        "keywords": "",
        "crumbs": [("Home", "index.html"), ("Resources", None), ("How Long Does ABA Take", None)],
        "primary_type": "Article",
    },
    "aba-therapy-cost.html": {
        "title": 'What ABA therapy costs and how insurance pays | On Target ABA',
        "desc": 'How insurance pays for ABA therapy, what documents you need, and what to do if your plan does not cover it. A plain guide for parents in Ohio and Utah.',
        "keywords": "",
        "crumbs": [("Home", "index.html"), ("Resources", None), ("ABA Therapy Cost", None)],
        "primary_type": "Article",
    },
    "your-first-visit.html": {
        "title": 'Your First Visit to On Target ABA, Step by Step | On Target ABA',
        "desc": 'From the first call to the first session: the tour, the screening, the evaluation and the assessment, explained step by step.',
        "keywords": "",
        "crumbs": [("Home", "index.html"), ("Resources", None), ("Your First Visit", None)],
        "primary_type": "Article",
    },
    "aba-for-toddlers.html": {
        "title": 'ABA Therapy for Toddlers (Ages 2 to 3) | On Target ABA',
        "desc": 'Play-based, one-to-one ABA therapy for toddlers ages 2 to 3 in Ohio and Utah. Why starting early matters. Short or no wait times, and we check your insurance.',
        "keywords": "",
        "crumbs": [("Home", "index.html"), ("Services", "our-services.html"), ("ABA for Toddlers", None)],
        "primary_type": "Service",
    },
    "aba-for-preschoolers.html": {
        "title": 'ABA Therapy for Preschoolers (Ages 3-5) — On Target ABA',
        "desc": 'Kindergarten readiness, social skills with peers, language development, and behavior support for preschool-age children with autism.',
        "keywords": "",
        "crumbs": [("Home", "index.html"), ("Services", "our-services.html"), ("ABA for Preschoolers", None)],
        "primary_type": "Service",
    },
    "aba-for-school-age.html": {
        "title": 'ABA Therapy for School-Age Children (Ages 6-12) — On Target ABA',
        "desc": 'After-school and summer ABA programs for school-age kids. Peer skills, IEP coordination with teachers, and behavior support at school.',
        "keywords": "",
        "crumbs": [("Home", "index.html"), ("Services", "our-services.html"), ("ABA for School-Age", None)],
        "primary_type": "Service",
    },
    "aba-for-teenagers.html": {
        "title": 'ABA Therapy for Older Kids and Preteens | On Target ABA',
        "desc": 'ABA therapy for older kids and preteens in Ohio and Utah: independence, focus and friendship skills. We serve children through age 14.',
        "keywords": "",
        "crumbs": [("Home", "index.html"), ("Services", "our-services.html"), ("ABA for Teenagers", None)],
        "primary_type": "Service",
    },
    "aba-for-nonverbal-children.html": {
        "title": 'ABA Therapy for Nonspeaking Children: Communication Pathways That Work — On Target ABA',
        "desc": 'AAC devices, PECS, sign language, verbal behavior. We expand whatever communication path works for your nonspeaking child.',
        "keywords": "",
        "crumbs": [("Home", "index.html"), ("Services", "our-services.html"), ("ABA for Nonspeaking Children", None)],
        "primary_type": "Service",
    },
}

# ---------------------------------------------------- per-page-type extras

OHIO_ONLY = ["Ohio"]


def service_node(name: str, url: str, desc: str, area: list[str] | None = None,
                 min_age: int | None = 2, max_age: int = 14) -> dict:
    audience = {"@type": "PeopleAudience", "suggestedMaxAge": max_age}
    if min_age is not None:
        audience["suggestedMinAge"] = min_age
    return {
        "@type": "Service",
        "name": name,
        "url": url,
        "description": desc,
        "provider": {"@id": f"{SITE}/#organization"},
        "serviceType": "Applied Behavior Analysis",
        "areaServed": [{"@type": "State", "name": a} for a in (area or ["Utah", "Ohio"])],
        "audience": audience,
    }

def medical_procedure_autism_testing(url: str) -> dict:
    return {
        "@type": "MedicalProcedure",
        "name": "Autism Spectrum Disorder Evaluation",
        "url": url,
        "procedureType": "https://schema.org/DiagnosticProcedure",
        "howPerformed": (
            "Parent interview &amp; developmental history; standardized autism "
            "assessment using validated tools; structured observation by a "
            "licensed psychologist; written diagnostic report; clear next steps."
        ),
        "preparation": "Bring developmental history, any prior reports, and your insurance information.",
        "followup": (
            "If diagnosed, we coordinate ABA therapy services so families do not "
            "have to start over with a new provider."
        ),
        "provider": {"@id": f"{SITE}/#organization"},
        "performer": {"@id": f"{SITE}/#organization"},
    }

def faq_extras() -> list[dict]:
    """Extract FAQPage from <details id="q-..."> elements in faqs.html.

    Self-documenting: the JSON-LD always mirrors the visible questions on the
    page. Any question added to the page (with an id="q-*" attribute on its
    <details> and an .rd-faq__a answer div) is automatically included in the
    next build.
    """
    faqs_path = ROOT / "faqs.html"
    if not faqs_path.exists():
        return []
    text = faqs_path.read_text(encoding="utf-8-sig", errors="ignore")
    qa: list[tuple[str, str]] = []
    # Match each <details id="q-..."> followed by its <summary><h3> question
    for m in re.finditer(
        r'<details\s+id="q-[^"]+"[^>]*>\s*<summary>\s*<h3[^>]*>(.*?)</h3>',
        text, re.S,
    ):
        q_raw = m.group(1)
        q = html.unescape(re.sub(r"<[^>]+>", " ", q_raw))
        q = re.sub(r"\s+", " ", q).strip()
        # Answer is in the first .rd-faq__a div after the <details> opening
        a_match = re.search(
            r'<div class="rd-faq__a"[^>]*>(.*?)</div>',
            text[m.start() : m.start() + 3000],
            re.S,
        )
        if not a_match:
            continue
        a = html.unescape(re.sub(r"<[^>]+>", " ", a_match.group(1)))
        a = re.sub(r"\s+", " ", a).strip()
        a = re.sub(r"\s+([.,;:!?)])", r"\1", a)
        if q and a:
            qa.append((q, a))
    if not qa:
        return []
    return [{
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": q,
                "acceptedAnswer": {"@type": "Answer", "text": a},
            }
            for q, a in qa
        ],
    }]

# Article dates from git: datePublished = first commit that added the page,
# dateModified = latest commit touching it. Update dateModified when a page
# is substantially revised.
ARTICLE_DATES = {
    "aba-therapy-guide.html": {"datePublished": "2026-06-04", "dateModified": "2026-12-04"},
    "signs-of-autism-in-toddlers.html": {"datePublished": "2026-06-17", "dateModified": "2026-12-03"},
    "signs-of-autism-in-girls.html": {"datePublished": "2026-06-17", "dateModified": "2026-12-03"},
    "late-autism-diagnosis.html": {"datePublished": "2026-06-17", "dateModified": "2026-12-04"},
    "aba-vs-speech-therapy.html": {"datePublished": "2026-06-17", "dateModified": "2026-12-03"},
    "aba-vs-occupational-therapy.html": {"datePublished": "2026-06-17", "dateModified": "2026-12-04"},
    "cost-of-autism-evaluation.html": {"datePublished": "2026-06-17", "dateModified": "2026-12-04"},
    "how-long-does-aba-therapy-take.html": {"datePublished": "2026-06-17", "dateModified": "2026-12-03"},
    "aba-therapy-cost.html": {"datePublished": "2026-12-28", "dateModified": "2026-12-28"},
    "your-first-visit.html": {"datePublished": "2026-12-28", "dateModified": "2026-12-28"},
}

H1_RE = re.compile(r"<h1\b[^>]*>([\s\S]*?)</h1>", re.I)


def page_h1(text: str, limit: int = 110) -> str:
    """First <h1> as plain text, cut at a word boundary to `limit` chars."""
    m = H1_RE.search(text)
    if not m:
        return ""
    h1 = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", m.group(1)))).strip()
    if len(h1) > limit:
        h1 = h1[:limit].rsplit(" ", 1)[0].rstrip(" ,;:")
    return h1


def unescape_ld(node):
    """JSON-LD is not HTML-decoded, so turn every entity (&amp;, &mdash;) into its character."""
    if isinstance(node, str):
        return html.unescape(node)
    if isinstance(node, list):
        return [unescape_ld(v) for v in node]
    if isinstance(node, dict):
        return {k: unescape_ld(v) for k, v in node.items()}
    return node


_DAY_SHORT = ["Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"]
_DAY_LONG = {
    "Mo": "Monday", "Tu": "Tuesday", "We": "Wednesday",
    "Th": "Thursday", "Fr": "Friday", "Sa": "Saturday", "Su": "Sunday",
}


def _opening_hours_to_spec(hours_str: str) -> dict | None:
    """Convert 'Mo-Fr 09:00-17:00' to an OpeningHoursSpecification node."""
    m = re.match(r"(\w{2})-(\w{2})\s+(\d{2}:\d{2})-(\d{2}:\d{2})", hours_str)
    if not m:
        return None
    d1, d2, opens, closes = m.groups()
    if d1 not in _DAY_SHORT or d2 not in _DAY_SHORT:
        return None
    i1, i2 = _DAY_SHORT.index(d1), _DAY_SHORT.index(d2)
    days = [_DAY_LONG[d] for d in _DAY_SHORT[i1 : i2 + 1]]
    return {
        "@type": "OpeningHoursSpecification",
        "dayOfWeek": days,
        "opens": opens,
        "closes": closes,
    }


def per_page_extras(slug: str, page: dict, page_url: str) -> list[dict]:
    t = page.get("primary_type")
    nodes: list[dict] = []
    if t == "AboutPage":
        nodes.append({
            "@type": "AboutPage",
            "@id": f"{page_url}#aboutpage",
            "name": page["title"],
            "url": page_url,
            "about": {"@id": f"{SITE}/#organization"},
            "mainEntity": {"@id": f"{SITE}/#organization"},
        })
    elif t == "ContactPage":
        nodes.append({
            "@type": "ContactPage",
            "@id": f"{page_url}#contactpage",
            "name": page["title"],
            "url": page_url,
            "about": {"@id": f"{SITE}/#organization"},
        })
    elif t == "FAQPage":
        nodes.extend(faq_extras())
    elif t == "MedicalProcedure":
        nodes.append(medical_procedure_autism_testing(page_url))
    elif t == "Service":
        # filename -> (name, description, optional service_node kwargs)
        services = {
            "center-based-aba-therapy.html": ("Center-Based ABA Therapy", "Structured 1-on-1 and group ABA sessions in a dedicated, kid-friendly clinic environment.", {}),
            "in-home-aba-therapy.html": ("In-Home ABA Therapy", "ABA therapy delivered in your home in Ohio, with built-in parent coaching.", {"area": OHIO_ONLY}),
            "early-intervention-autism-program.html": ("Early Intervention Autism Program", "Specialized day program for young children with autism focused on maximal early gains.", {}),
            "school-based-aba-therapy.html": ("School-Based ABA Therapy", "ABA therapy delivered at your child's school in Ohio, coordinated with teachers and the IEP team.", {"area": OHIO_ONLY}),
            "our-services.html": ("ABA Therapy Services", "Comprehensive ABA therapy programs including center-based, in-home, school-based, early intervention, and autism testing.", {}),
            "aba-for-toddlers.html": ("ABA Therapy for Toddlers", "Play-based, one-to-one ABA therapy for toddlers ages 2 to 3, with parent coaching.", {"max_age": 3}),
            "aba-for-preschoolers.html": ("ABA Therapy for Preschoolers", "ABA therapy for preschoolers ages 3 to 5: kindergarten readiness, peer social skills, language growth and calmer transitions.", {"min_age": 3, "max_age": 5}),
            "aba-for-school-age.html": ("ABA Therapy for School-Age Children", "After-school ABA therapy for school-age kids: homework routines, peer skills, IEP goals and behavior at school.", {"min_age": 6}),
            "aba-for-teenagers.html": ("ABA Therapy for Older Kids and Preteens", "ABA therapy for older kids and preteens up to age 14: independence, focus and friendship skills.", {"min_age": None}),
            "aba-for-nonverbal-children.html": ("ABA Therapy for Nonspeaking Children", "ABA therapy for nonspeaking children using AAC, PECS, sign and verbal behavior, following whatever communication path works for your child.", {}),
        }
        info = services.get(slug)
        if info:
            nodes.append(service_node(info[0], page_url, info[1], **info[2]))
    elif t == "Article":
        dates = ARTICLE_DATES.get(slug, {})
        nodes.append({
            "@type": "Article",
            "@id": f"{page_url}#article",
            "headline": page.get("h1") or page["title"],
            "description": page["desc"],
            "url": page_url,
            "author": {"@id": f"{SITE}/#organization"},
            "publisher": {"@id": f"{SITE}/#organization"},
            "image": resolve_og_image(slug),
            **dates,
        })
    elif t == "Blog":
        nodes.append({
            "@type": "Blog",
            "@id": f"{page_url}#blog",
            "name": "On Target ABA Blog",
            "url": page_url,
            "publisher": {"@id": f"{SITE}/#organization"},
            "description": page["desc"],
        })

    # For every page that lists clinic ids (LocalLocation pages and city
    # overview pages), emit a standalone MedicalClinic node so validators see
    # a fully-described LocalBusiness node at the page level, not just a
    # nested department inside the Organisation node.
    clinic_ids = page.get("clinics") or []
    if clinic_ids:
        dept_by_frag = {
            d["@id"].rsplit("#", 1)[-1]: d
            for d in ORG_LD.get("department", [])
        }
        for cid in clinic_ids:
            dept = dept_by_frag.get(cid)
            if not dept:
                continue
            node = dict(dept)
            # parentOrganization links back to the root Organisation node.
            node["parentOrganization"] = {"@id": f"{SITE}/#organization"}
            # openingHoursSpecification is the structured form of openingHours.
            oh = node.get("openingHours")
            if oh:
                spec = _opening_hours_to_spec(oh)
                if spec:
                    node["openingHoursSpecification"] = [spec]
            nodes.append(node)

    return nodes

# ----------------------------------------------------------- HTML helpers

START_MARK = "<!-- auto-seo-start -->"
END_MARK = "<!-- auto-seo-end -->"
CRUMB_START = "<!-- auto-crumb-start -->"
CRUMB_END = "<!-- auto-crumb-end -->"

AUTO_SEO_RE = re.compile(
    re.escape(START_MARK) + r"[\s\S]*?" + re.escape(END_MARK) + r"\s*", re.M
)
AUTO_CRUMB_RE = re.compile(
    re.escape(CRUMB_START) + r"[\s\S]*?" + re.escape(CRUMB_END) + r"\s*", re.M
)

# Cards whose headline makes a wait claim ("without the wait", "NO Waitlist") use the neutral
# default card until the owners settle the wait wording (Q1581); then restore or reword them.
HELD_CARDS = {"index.html", "autism-testing.html"}


def resolve_og_image(slug: str) -> str:
    """Return the SVG OG image URL for this page if one exists in
    assets/og/, else fall back to the 1200x630 brand card.

    Slug mapping: `index.html` -> `home.svg`; everything else strips the
    `.html` suffix. Generated by scripts/gen-og-images.mjs.
    """
    default = f"{SITE}/assets/images/og-default-2026.png"
    if slug in HELD_CARDS:
        return default
    if slug == "index.html":
        og_name = "home.svg"
    else:
        og_name = slug.replace(".html", "") + ".svg"
    png_name = og_name[:-4] + ".png"
    if (ROOT / "assets" / "og" / png_name).exists():
        # Facebook does not render SVG og:image; scripts/render-og-png.py makes these.
        return f"{SITE}/assets/og/{png_name}"
    og_path = ROOT / "assets" / "og" / og_name
    if og_path.exists():
        return f"{SITE}/assets/og/{og_name}"
    return default


def clean_url(slug: str) -> str:
    """Public URL for a flat page: /about.html -> /about (no trailing slash; Pages serves /about and 308s /about/)."""
    return f"{SITE}/" if slug == "index.html" else f"{SITE}/{slug[:-5] if slug.endswith('.html') else slug}"


def build_head_block(slug: str, page: dict) -> str:
    page_url = clean_url(slug)
    title = page["title"]
    desc = page["desc"]
    keywords = page.get("keywords", "")
    # Prefer per-page generated OG image (1200x630 SVG); fall back to logo.
    image = asset_url(page.get("image") or resolve_og_image(slug))
    noindex = page.get("noindex", False)
    # Admin overrides (assets/data/page-seo.json) can split og:* and
    # twitter:* away from the default title/desc. Fall back to title/desc
    # when no override is set so the existing pages are byte-identical.
    og_title = page.get("og_title") or title
    og_description = page.get("og_description") or desc
    twitter_title = page.get("twitter_title") or title
    twitter_description = page.get("twitter_description") or desc
    twitter_image = asset_url(page.get("twitter_image") or image)

    # Only the last crumb may stand for the current page; an unlinked middle
    # crumb (e.g. "Legal") has no URL of its own, so it is left out of the LD.
    crumb_items = []
    crumbs = page["crumbs"]
    for idx, (label, href) in enumerate(crumbs):
        if href is None and idx != len(crumbs) - 1:
            continue
        crumb_items.append({
            "@type": "ListItem",
            "position": len(crumb_items) + 1,
            "name": label,
            "item": page_url if href is None else clean_url(href),
        })

    clinic_ids = page.get("clinics") or []
    if clinic_ids:
        about = [{"@id": f"{SITE}/#{c}"} for c in clinic_ids]
        about = about[0] if len(about) == 1 else about
    else:
        about = {"@id": f"{SITE}/#organization"}

    webpage_node = {
        "@type": "WebPage",
        "@id": f"{page_url}#webpage",
        "url": page_url,
        "name": title,
        "description": desc,
        "isPartOf": {"@id": f"{SITE}/#website"},
        "about": about,
        "inLanguage": "en-US",
        "breadcrumb": {"@id": f"{page_url}#breadcrumb"},
        "primaryImageOfPage": {"@type": "ImageObject", "url": image},
    }

    breadcrumb_node = {
        "@type": "BreadcrumbList",
        "@id": f"{page_url}#breadcrumb",
        "itemListElement": crumb_items,
    }

    graph_nodes = [ORG_LD, WEBSITE_LD, webpage_node, breadcrumb_node]
    graph_nodes.extend(per_page_extras(slug, page, page_url))

    jsonld = {
        "@context": "https://schema.org",
        "@graph": graph_nodes,
    }

    jsonld_str = json.dumps(unescape_ld(jsonld), indent=2, ensure_ascii=False).replace("</", "<\\/")

    robots_line = ""
    if noindex:
        robots_line = '<meta name="robots" content="noindex, nofollow" />'

    head_lines = [
        START_MARK,
        f'<link rel="canonical" href="{page_url}" />',
        # Self-referential hreflang on every page. Site is currently
        # English-only (en-US) for US-Utah and US-Ohio regions. If/when
        # Spanish or other language variants ship, add additional
        # <link rel="alternate" hreflang="..."> entries here.
        f'<link rel="alternate" hreflang="en-us" href="{page_url}" />',
        f'<link rel="alternate" hreflang="x-default" href="{page_url}" />',
        '<meta name="theme-color" content="#08424C" />',
        f'<meta name="keywords" content="{keywords}" />',
        '<meta name="author" content="On Target ABA" />',
        '<meta name="publisher" content="On Target ABA, LLC" />',
        robots_line,
        '<meta property="og:type" content="website" />',
        '<meta property="og:site_name" content="On Target ABA" />',
        '<meta property="og:locale" content="en_US" />',
        f'<meta property="og:url" content="{page_url}" />',
        f'<meta property="og:title" content="{og_title}" />',
        f'<meta property="og:description" content="{og_description}" />',
        f'<meta property="og:image" content="{image}" />',
        ('<meta property="og:image:width" content="1200" />'
         if ('/assets/og/' in image or image.endswith('og-default-2026.png')) else
         '<meta property="og:image:width" content="734" />'),
        ('<meta property="og:image:height" content="630" />'
         if ('/assets/og/' in image or image.endswith('og-default-2026.png')) else
         '<meta property="og:image:height" content="120" />'),
        '<meta name="twitter:card" content="summary_large_image" />',
        '<meta name="twitter:site" content="@ontargetaba" />',
        f'<meta name="twitter:title" content="{twitter_title}" />',
        f'<meta name="twitter:description" content="{twitter_description}" />',
        f'<meta name="twitter:image" content="{twitter_image}" />',
        '<script type="application/ld+json">',
        jsonld_str,
        '</script>',
        END_MARK,
    ]
    return "\n".join(l for l in head_lines if l).strip() + "\n"


def build_breadcrumb_html(page: dict) -> str:
    """Server-render visible breadcrumb nav into static HTML so bots
    without JS, link previewers, and Lighthouse all see it. header.js
    detects the existing nav and skips its own runtime render to avoid
    duplicates. JSON-LD BreadcrumbList ships separately via the @graph
    in build_head_block()."""
    crumbs = page["crumbs"]
    if len(crumbs) <= 1:
        return ""  # no breadcrumb on the homepage
    parts = []
    for i, (label, href) in enumerate(crumbs):
        is_last = i == len(crumbs) - 1
        if href is None or is_last:
            parts.append(
                f'<span class="text-ink font-semibold" aria-current="page">{label}</span>'
            )
        else:
            clean_href = "/" if href == "index.html" else f"/{href.replace('.html', '')}"
            parts.append(
                f'<a href="{clean_href}" class="inline-block py-3 -my-3 hover:text-coral transition">{label}</a>'
            )
    sep = '<svg class="w-3 h-3 text-mute shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" aria-hidden="true"><path d="M9 5l7 7-7 7"/></svg>'
    inner = f' {sep} '.join(parts)
    return (
        f'{CRUMB_START}\n'
        f'<nav aria-label="Breadcrumb" class="bg-cream/60 border-b border-line" data-static-breadcrumb>\n'
        f'  <div class="max-w-7xl mx-auto px-5 py-3 text-sm text-mute flex items-center gap-2 flex-wrap">\n'
        f'    {inner}\n'
        f'  </div>\n'
        f'</nav>\n'
        f'{CRUMB_END}\n'
    )


def inject(path: Path, slug: str, page: dict) -> bool:
    raw = path.read_bytes()
    # strip BOM if present so regex operates on plain text
    bom = raw.startswith(b"\xef\xbb\xbf")
    text = raw[3:].decode("utf-8") if bom else raw.decode("utf-8")
    orig = text

    # 1) Strip any prior auto-injection
    text = AUTO_SEO_RE.sub("", text)
    text = AUTO_CRUMB_RE.sub("", text)

    # 2) Build new blocks
    if page.get("primary_type") == "Article":
        page = dict(page, h1=page_h1(text))
    head_block = build_head_block(slug, page)
    crumb_block = build_breadcrumb_html(page)

    # 3) Inject SEO block right before </head>
    if "</head>" not in text:
        print(f"  ! no </head> in {slug}, skipping")
        return False
    text = text.replace("</head>", head_block + "</head>", 1)

    # 4) Inject breadcrumbs immediately after the closing </header>.
    # Most pages now use the data-driven `<div id="site-header">` slot
    # filled by assets/js/header.js at runtime, so we anchor to that
    # if the static </header> isn't present.
    if crumb_block:
        if "</header>" in text:
            text = text.replace("</header>", "</header>\n" + crumb_block, 1)
        elif '<div id="site-header"></div>' in text:
            text = text.replace(
                '<div id="site-header"></div>',
                '<div id="site-header"></div>\n' + crumb_block,
                1,
            )
        else:
            print(f"  ! no </header> or #site-header in {slug}, breadcrumb skipped")

    if text == orig:
        return False

    out = (b"\xef\xbb\xbf" if bom else b"") + text.encode("utf-8")
    path.write_bytes(out)
    return True


def load_admin_overrides() -> dict:
    """Per-page SEO overrides written by the admin dashboard
    (/admin/page-seo-editor.html). File shape:
        { "schemaVersion": 1,
          "pages": {
            "contact": { "title": "...", "description": "...",
                         "ogTitle": "...", "ogDescription": "...",
                         "ogImage": "...", "keywords": "...",
                         "twitterTitle": "...", "twitterDescription": "...",
                         "twitterImage": "..." }, ... } }

    Keys here are slugs without the .html extension; the merge below
    handles the .html lookup. Missing file = no overrides, no error.
    """
    f = ROOT / "assets" / "data" / "page-seo.json"
    if not f.exists():
        return {}
    try:
        with f.open("r", encoding="utf-8") as fh:
            data = json.load(fh)
        return data.get("pages") if isinstance(data, dict) else {}
    except Exception as e:
        print(f"  ! could not read assets/data/page-seo.json: {e}")
        return {}


def merge_overrides(slug: str, cfg: dict, overrides: dict) -> dict:
    """Apply an admin override entry on top of the built-in SEO_PAGES row.
    Returns a new dict; the underlying SEO_PAGES dict stays untouched.
    """
    key = slug.replace(".html", "")
    o = overrides.get(key) or {}
    if not o:
        return cfg
    out = dict(cfg)
    # Map the editor's camelCase field names to inject-seo's keys.
    # Use `in o` checks (not truthiness) so an admin clearing a field
    # to "" actually unsets the override instead of being a no-op.
    mapping = {
        "title": "title",
        "description": "desc",
        "keywords": "keywords",
        "ogImage": "image",
        "ogTitle": "og_title",
        "ogDescription": "og_description",
        "twitterTitle": "twitter_title",
        "twitterDescription": "twitter_description",
        "twitterImage": "twitter_image",
    }
    for src, dst in mapping.items():
        if src not in o:
            continue
        val = o[src]
        if val == "" or val is None:
            # Admin explicitly cleared this field — remove the override
            # so the built-in default takes over again.
            out.pop(dst, None)
        else:
            out[dst] = val
    return out


def main():
    pages = sorted(ROOT.glob("*.html"))
    overrides = load_admin_overrides()
    if overrides:
        print(f"  i loaded {len(overrides)} admin SEO override(s)")
    touched = 0
    for p in pages:
        slug = p.name
        cfg = SEO_PAGES.get(slug)
        if not cfg:
            print(f"  - {slug}: no SEO config, skipping")
            continue
        cfg = merge_overrides(slug, cfg, overrides)
        if inject(p, slug, cfg):
            print(f"  + {slug}")
            touched += 1
        else:
            print(f"    {slug} (no changes)")
    print(f"Done. {touched}/{len(pages)} files updated.")


if __name__ == "__main__":
    main()
