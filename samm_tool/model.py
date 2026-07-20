"""OWASP SAMM v2 model.

Faithful structure of SAMM v2: 5 Business Functions, each with 3 Security
Practices (15 total), each practice with 2 Streams (A/B), each stream assessed
across 3 maturity levels. The per-level text is a concise objective for that
stream+level (summarised from the OWASP SAMM v2 model, CC BY-SA 4.0).

Reference: https://owaspsamm.org — see NOTICE for attribution.
"""

SAMM_VERSION = "2.0"

# code -> (business function, practice name, {stream: (stream name, {level: objective})})
MODEL = {
    # ---------------------------------------------------------------- Governance
    "SM": ("Governance", "Strategy & Metrics", {
        "A": ("Create and Promote", {
            1: "Identify organizational drivers and build a basic security strategy.",
            2: "Publish a unified strategic roadmap aligned to business risk.",
            3: "Continuously align the strategy with evolving business goals."}),
        "B": ("Measure and Improve", {
            1: "Define a basic set of security metrics.",
            2: "Set measurable objectives and track them over time.",
            3: "Drive strategy and investment decisions from metrics."}),
    }),
    "PC": ("Governance", "Policy & Compliance", {
        "A": ("Policy and Standards", {
            1: "Establish baseline security policies and standards.",
            2: "Map policies to a framework and make them testable.",
            3: "Enforce and continuously update policies."}),
        "B": ("Compliance Management", {
            1: "Identify applicable external compliance obligations.",
            2: "Build a compliance mapping and evidence process.",
            3: "Continuously verify and report compliance."}),
    }),
    "EG": ("Governance", "Education & Guidance", {
        "A": ("Training and Awareness", {
            1: "Provide basic security awareness training.",
            2: "Deliver role-based technical security training.",
            3: "Measure training effectiveness and adapt."}),
        "B": ("Organization and Culture", {
            1: "Identify security champions informally.",
            2: "Establish a formal security champion program.",
            3: "Embed security ownership across all teams."}),
    }),
    # ------------------------------------------------------------------- Design
    "TA": ("Design", "Threat Assessment", {
        "A": ("Application Risk Profile", {
            1: "Build basic application risk profiles.",
            2: "Standardize risk profiling across the portfolio.",
            3: "Drive decisions from application risk profiles."}),
        "B": ("Threat Modeling", {
            1: "Perform best-effort threat modeling for high-risk apps.",
            2: "Standardize a threat modeling methodology.",
            3: "Continuously improve and automate threat modeling."}),
    }),
    "SR": ("Design", "Security Requirements", {
        "A": ("Software Requirements", {
            1: "Capture high-level security requirements.",
            2: "Standardize and reuse security requirements.",
            3: "Continuously refine requirements from feedback."}),
        "B": ("Supplier Security", {
            1: "Identify security expectations for suppliers.",
            2: "Include security in supplier agreements.",
            3: "Continuously assess supplier security."}),
    }),
    "SA": ("Design", "Security Architecture", {
        "A": ("Architecture Design", {
            1: "Apply basic secure design principles.",
            2: "Provide reference architectures and patterns.",
            3: "Continuously validate and evolve architecture."}),
        "B": ("Technology Management", {
            1: "Identify approved technologies.",
            2: "Manage a standard secure technology baseline.",
            3: "Continuously manage technology risk."}),
    }),
    # ------------------------------------------------------------- Implementation
    "SB": ("Implementation", "Secure Build", {
        "A": ("Build Process", {
            1: "Establish a repeatable build process.",
            2: "Automate the build with integrated security checks.",
            3: "Enforce a fully automated, hardened build pipeline."}),
        "B": ("Software Dependencies", {
            1: "Inventory software dependencies.",
            2: "Track and evaluate dependency risk (SCA/SBOM).",
            3: "Continuously manage and remediate dependency risk."}),
    }),
    "SD": ("Implementation", "Secure Deployment", {
        "A": ("Deployment Process", {
            1: "Use a repeatable deployment process.",
            2: "Automate deployment with security gates.",
            3: "Enforce hardened, verifiable deployments."}),
        "B": ("Secret Management", {
            1: "Remove hardcoded secrets from code.",
            2: "Centralize secret management.",
            3: "Automate secret rotation and auditing."}),
    }),
    "DM": ("Implementation", "Defect Management", {
        "A": ("Defect Tracking", {
            1: "Track security defects centrally.",
            2: "Standardize severity ratings and SLAs.",
            3: "Drive defect prevention from analysis."}),
        "B": ("Metrics and Feedback", {
            1: "Collect basic defect metrics.",
            2: "Analyze defect trends and feedback.",
            3: "Continuously improve from defect metrics."}),
    }),
    # -------------------------------------------------------------- Verification
    "AA": ("Verification", "Architecture Assessment", {
        "A": ("Architecture Validation", {
            1: "Review architecture against requirements ad hoc.",
            2: "Systematically validate the security architecture.",
            3: "Continuously assess the architecture."}),
        "B": ("Architecture Mitigation", {
            1: "Identify architecture-level mitigations.",
            2: "Standardize mitigation of architecture flaws.",
            3: "Continuously improve architecture mitigations."}),
    }),
    "RT": ("Verification", "Requirements-driven Testing", {
        "A": ("Control Verification", {
            1: "Test key security controls.",
            2: "Derive test cases from security requirements.",
            3: "Automate control verification."}),
        "B": ("Misuse/Abuse Testing", {
            1: "Perform basic abuse-case testing.",
            2: "Standardize misuse/abuse testing.",
            3: "Continuously evolve abuse-case testing."}),
    }),
    "ST": ("Verification", "Security Testing", {
        "A": ("Scalable Baseline", {
            1: "Perform automated security testing (SAST/DAST).",
            2: "Integrate scalable testing into the SDLC.",
            3: "Continuously tune automated security testing."}),
        "B": ("Deep Understanding", {
            1: "Perform manual expert testing on high-risk apps.",
            2: "Standardize deep manual assessment.",
            3: "Continuously improve deep testing."}),
    }),
    # --------------------------------------------------------------- Operations
    "IM": ("Operations", "Incident Management", {
        "A": ("Incident Detection", {
            1: "Establish basic detection and logging.",
            2: "Standardize detection with defined triggers.",
            3: "Continuously improve detection capability."}),
        "B": ("Incident Response", {
            1: "Define a basic incident response process.",
            2: "Standardize and regularly test response.",
            3: "Continuously improve incident response."}),
    }),
    "EM": ("Operations", "Environment Management", {
        "A": ("Configuration Hardening", {
            1: "Apply baseline configuration hardening.",
            2: "Standardize hardening across environments.",
            3: "Continuously verify hardening."}),
        "B": ("Patching and Updating", {
            1: "Patch reactively when issues arise.",
            2: "Standardize a patch management process.",
            3: "Continuously and automatically patch."}),
    }),
    "OM": ("Operations", "Operational Management", {
        "A": ("Data Protection", {
            1: "Identify and protect sensitive data.",
            2: "Standardize data protection controls.",
            3: "Continuously manage data protection."}),
        "B": ("Legacy Management", {
            1: "Track system and end-of-life status.",
            2: "Standardize decommissioning of legacy systems.",
            3: "Continuously manage legacy risk."}),
    }),
}

# Business functions in canonical SAMM order.
BUSINESS_FUNCTIONS = ["Governance", "Design", "Implementation", "Verification", "Operations"]
STREAMS = ("A", "B")
LEVELS = (1, 2, 3)


def practice_codes():
    """All 15 practice codes in canonical order."""
    return list(MODEL.keys())


def business_function(code):
    return MODEL[code][0]


def practice_name(code):
    return MODEL[code][1]


def stream_name(code, stream):
    return MODEL[code][2][stream][0]


def level_objective(code, stream, level):
    return MODEL[code][2][stream][1][level]


def practices_in(function):
    """Practice codes belonging to a business function."""
    return [c for c in MODEL if MODEL[c][0] == function]
