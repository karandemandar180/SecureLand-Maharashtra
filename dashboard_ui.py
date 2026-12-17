
import html
import streamlit as st


def render_premium_dashboard(role, role_label, summary, workflow_counts):

    # ==========================================
    # PREMIUM HERO BANNER
    # ==========================================

    st.html("""
    <div style="
        background:linear-gradient(125deg,#0B1F3A 0%,#164E8A 100%);
        padding:36px 32px;
        border-radius:20px;
        color:#FFFFFF;
        margin-bottom:24px;
        border:1px solid #D6A84F;
        box-shadow:0 8px 28px rgba(11,31,58,.18);
    ">
        <div style="
            font-size:13px;
            letter-spacing:2px;
            color:#D6A84F;
            font-weight:700;
        ">
            MAHARASHTRA STATE INNOVATION EDITION
        </div>

        <div style="
            color:#FFFFFF;
            font-size:34px;
            font-weight:800;
            line-height:1.35;
            margin:12px 0;
        ">
            SecureLand Maharashtra
        </div>

        <div style="
            color:#FFFFFF;
            font-size:18px;
            font-weight:600;
        ">
            Digital Land Records |
            Digital Forensics |
            Integrity |
            Fraud Detection
        </div>

        <div style="
            margin-top:16px;
            font-size:14px;
            color:#E3ECF8;
        ">
            Secure Digital Governance |
            Bridging Technology & Digital Trust
        </div>
    </div>
    """)

    # ==========================================
    # ROLE WELCOME PANEL
    # ==========================================

    safe_role_label = html.escape(str(role_label))
    safe_role = html.escape(str(role))

    st.html(f"""
    <div style="
        background:#FFFFFF;
        padding:20px 24px;
        border-radius:14px;
        border-left:5px solid #D6A84F;
        margin-bottom:22px;
        box-shadow:0 4px 14px rgba(11,31,58,.06);
    ">
        <div style="
            color:#0B1F3A;
            font-size:20px;
            font-weight:800;
        ">
            Welcome, {safe_role_label}
        </div>

        <div style="
            color:#52657D;
            margin-top:7px;
            font-size:14px;
        ">
            Role: {safe_role} |
            SecureLand Government Workspace
        </div>
    </div>
    """)

    # ==========================================
    # PREMIUM KPI DASHBOARD
    # ==========================================

    st.subheader("Platform Overview")

    metrics = [
        ("Land Records", summary.get("land_records", 0), "📋"),
        ("Evidence Files", summary.get("evidence", 0), "📁"),
        ("Custody Events", summary.get("custody_events", 0), "🔗"),
        ("Forensic Results", summary.get("tool_results", 0), "🔬"),
        ("Integrity Logs", summary.get("integrity_logs", 0), "🛡️"),
        ("Fraud Risk Logs", summary.get("fraud_risk_logs", 0), "⚠️"),
        ("Ledger Entries", summary.get("blockchain_ledger", 0), "🔐"),
    ]

    card_html = """
    <style>
        .sl-kpi-grid {
            display: grid;
            grid-template-columns: repeat(4, minmax(0, 1fr));
            gap: 16px;
            margin: 12px 0 28px 0;
        }

        .sl-kpi-card {
            background: linear-gradient(145deg, #FFFFFF, #F3F7FC);
            border: 1px solid #DCE5F0;
            border-top: 4px solid #D6A84F;
            border-radius: 15px;
            padding: 20px 18px;
            box-shadow: 0 5px 18px rgba(11,31,58,.07);
            min-height: 125px;
            transition: transform .2s ease, box-shadow .2s ease;
        }

        .sl-kpi-card:hover {
            transform: translateY(-4px);
            box-shadow: 0 10px 24px rgba(11,31,58,.13);
        }

        .sl-kpi-icon {
            font-size: 25px;
            margin-bottom: 12px;
        }

        .sl-kpi-label {
            color: #52657D;
            font-size: 13px;
            font-weight: 700;
            margin-bottom: 8px;
        }

        .sl-kpi-value {
            color: #0B1F3A;
            font-size: 30px;
            font-weight: 800;
            line-height: 1.2;
        }

        @media (max-width: 900px) {
            .sl-kpi-grid {
                grid-template-columns: repeat(2, minmax(0, 1fr));
            }
        }

        @media (max-width: 480px) {
            .sl-kpi-grid {
                grid-template-columns: 1fr;
            }
        }
    </style>

    <div class="sl-kpi-grid">
    """

    for label, value, emoji in metrics:

        safe_label = html.escape(str(label))
        safe_value = html.escape(str(value))
        safe_emoji = html.escape(str(emoji))

        card_html += f"""
        <div class="sl-kpi-card">
            <div class="sl-kpi-icon">{safe_emoji}</div>

            <div class="sl-kpi-label">
                {safe_label}
            </div>

            <div class="sl-kpi-value">
                {safe_value}
            </div>
        </div>
        """

    card_html += """
    </div>
    """

    st.html(card_html)

    # ==========================================
    # GOVERNMENT WORKFLOW STATUS
    # ==========================================

    st.subheader("Government Workflow Status")

    if workflow_counts:

        workflow_data = [
            {
                "Status": str(status),
                "Applications": count
            }
            for status, count in workflow_counts.items()
        ]

        st.dataframe(
            workflow_data,
            width="stretch",
            hide_index=True
        )

    else:

        st.info(
            "No workflow applications registered yet."
        )

    # ==========================================
    # PROTOTYPE NOTICE
    # ==========================================

    st.html("""
    <div style="
        background:#FFF8E8;
        border:1px solid #E8D19C;
        border-left:5px solid #D6A84F;
        padding:15px 18px;
        border-radius:10px;
        margin-top:20px;
        color:#624B20;
        font-size:13px;
    ">
        <strong>Prototype Notice</strong><br>
        SecureLand is a State Innovation demonstration prototype.
        It is not an official government land-record service.
    </div>
    """)
