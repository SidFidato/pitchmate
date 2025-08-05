from flask import Flask, render_template, request, make_response
from config import Config
from openai import OpenAI
from fpdf import FPDF  # You'll need to install fpdf: pip install fpdf
from datetime import datetime

app = Flask(__name__)
app.config.from_object(Config)

openai_api_key = app.config.get("OPENAI_API_KEY")
if not openai_api_key:
    raise RuntimeError("OPENAI_API_KEY not configured.")

client = OpenAI(api_key=openai_api_key)

@app.route('/')
def home():
    return render_template('index.html')
    

@app.route('/pitch', methods=['GET', 'POST'])
def pitch():
    if request.method == 'POST':
        your_name = request.form['your_name']
        your_company = request.form['your_company']
        your_position = request.form['your_position']
        if your_position == "Other":
            your_position = request.form.get('custom_position', '')

        your_contact = request.form['your_contact']
        brand = request.form['brand']

        # Handle niche
        niche_list = request.form.getlist('niche')
        if "Other" in niche_list:
            custom_niche = request.form.get('custom_niche', '')
            niche_list.remove("Other")
            if custom_niche:
                niche_list.append(custom_niche)
        niche = ", ".join(niche_list)

        tone = request.form['tone']
        lang = "English"  # fixed

        # Social Stats
        instagram = request.form.get('instagram_followers', '')
        youtube = request.form.get('youtube_subs', '')
        tiktok = request.form.get('tiktok_followers', '')
        other_platform = request.form.get('other_platform', '')
        other_followers = request.form.get('other_followers', '')

        social_stats = []
        followers_count = 0  # used to estimate value if needed

        if instagram:
            social_stats.append(f"Instagram: {instagram} followers")
            followers_count += int(instagram.replace(',', ''))
        if youtube:
            social_stats.append(f"YouTube: {youtube} subscribers")
            followers_count += int(youtube.replace(',', ''))
        if tiktok:
            social_stats.append(f"TikTok: {tiktok} followers")
            followers_count += int(tiktok.replace(',', ''))
        if other_platform and other_followers:
            social_stats.append(f"{other_platform}: {other_followers} followers")
            followers_count += int(other_followers.replace(',', ''))

        stats_str = "\n".join(social_stats)

        # Collaboration type & engagement logic
        collab_type = request.form.get("collab_type", "gifted")
        engagement_rate = request.form.get("engagement_rate", "").strip()

        if collab_type == "paid":
            if not engagement_rate:
                engagement_rate = "3.0"  # fallback
            estimated_value = calculate_estimated_rate(followers_count, float(engagement_rate))
        else:
            estimated_value = "This is a gifted collaboration, no payment expected."

        # Generate prompt
        prompt = generate_prompt(
            your_name, your_company, your_position, your_contact,
            brand, niche, tone, lang, stats_str, collab_type,
            engagement_rate, estimated_value
        )

        # OpenAI API Call
        response = client.chat.completions.create(
            model="gpt-4",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7
        )

        generated_pitch = response.choices[0].message.content

        return render_template('result.html', pitch=generated_pitch)

    return render_template('pitch.html')



def generate_prompt(
    your_name, your_company, your_position, your_contact,
    brand, niche, tone, lang, stats_str=None,
    collab_type=None, engagement_rate=None, estimated_value=None
):
    company_line = f" from {your_company}" if your_company else ""

    if lang.lower() == "hinglish":
        lang_instruction = "in Hinglish (a mix of Hindi and English, casual and relatable)"
    else:
        lang_instruction = "in English (professional tone)"

    stats_section = f"\n\nHere are their social stats:\n{stats_str}" if stats_str else ""

    collab_info = f"""
This is a {collab_type} collaboration.
Estimated engagement rate: {engagement_rate}%
Estimated value: {estimated_value}
""".strip()

    return f"""
You are writing an outreach message {lang_instruction}.

The message is from a {niche} UGC creator named {your_name}{company_line}, who is a {your_position}.
Their contact information is: {your_contact}.{stats_section}

{collab_info}

Write a short, clear, and engaging pitch addressed to the brand: {brand}.
Tone should be {tone}. Mention UGC collaboration possibilities and how the creator can bring value.
Close the message politely, and re-include the creator’s name and contact info at the end.
"""

def calculate_estimated_rate(followers, engagement_rate):
    """
    Estimate a price in USD based on followers and engagement rate.
    This is a simple formula you can tweak as per your pricing model.
    """
    try:
        base_rate = (followers / 1000) * (engagement_rate / 100) * 20  # Basic formula
        return f"${base_rate:.2f} (approximate value based on engagement and reach)"
    except Exception as e:
        return "Could not calculate estimated value."

@app.route('/contract', methods=['GET', 'POST'])
def contract():
    if request.method == 'POST':
        creator_name = request.form['creator_name']
        brand_name = request.form['brand_name']
        platform = request.form['platform']
        collab_type = request.form['collab_type']
        payment = request.form.get('payment', 'N/A')
        timeline = request.form['timeline']
        custom_clause = request.form.get('custom_clause', '')
        today_date = datetime.today().strftime("%B %d, %Y")

        # Deliverables
        deliverables = []
        if 'Reels' in request.form.getlist('deliverables'):
            count = request.form.get('reels_count', '1')
            deliverables.append(f"{count} Reels")
        if 'Stories' in request.form.getlist('deliverables'):
            count = request.form.get('stories_count', '1')
            deliverables.append(f"{count} Stories")
        if 'Static Posts' in request.form.getlist('deliverables'):
            count = request.form.get('posts_count', '1')
            deliverables.append(f"{count} Static Posts")
        deliverables_str = ", ".join(deliverables)

        contract_text = (
            f"UGC COLLABORATION AGREEMENT\n\n"
            f"This User Generated Content (UGC) Contract is made and entered into by and between:\n\n"
            f"Creator: {creator_name}\n"
            f"Brand: {brand_name}\n"
            f"Platform: {platform}\n"
            f"Deliverables: {deliverables_str}\n"
            f"Timeline: {timeline}\n"
            f"Collaboration Type: {collab_type}\n"
            f"Payment: {payment}\n\n"

            "1. Content Ownership\n"
            "Creator retains ownership of the original content created. However, the brand is granted a license to use the content for marketing, social media, and promotional purposes.\n\n"

            "2. Usage Rights\n"
            f"The Brand may use the content on {platform} for a period of 12 months unless otherwise agreed in writing.\n\n"

            "3. Payment Terms\n"
            f"{'This is a paid collaboration. Brand agrees to pay the Creator ' + payment + ' within 7 days of content delivery.' if collab_type.lower() == 'paid' else 'This is a gifted collaboration with no payment involved.'}\n\n"

            "4. Termination Clause\n"
            "Either party may terminate the agreement with written notice if the other party fails to meet the agreed obligations.\n\n"

            "5. Confidentiality\n"
            "Both parties agree to keep the terms of this agreement confidential unless required by law.\n\n"

            "6. Indemnification\n"
            "Each party agrees to indemnify and hold the other harmless from any legal claims or liabilities arising from the content or breach of agreement.\n\n"

            "7. Governing Law\n"
            "This agreement shall be governed by and construed in accordance with the laws of the applicable jurisdiction.\n\n"
        )

        if custom_clause:
            contract_text += f"8. Custom Clause\n{custom_clause}\n\n"

        contract_text += (
            "\n\nIN WITNESS WHEREOF, the parties have executed this agreement on the date it was generated.\n\n"
            f"Creator:\n"
            f"Name:      {creator_name}\n"
            f"Signature: __________________________\n"
            f"Date:      {today_date}\n\n"
            f"Brand:\n"
            f"Name:      {brand_name}\n"
            f"Signature: __________________________\n"
            f"Date:      {today_date}\n"
        )

        return render_template('contract_preview.html', contract_text=contract_text)

    return render_template('contract_form.html')


@app.route('/download_contract_pdf', methods=['POST'])
def download_contract_pdf():
    contract_text = request.form.get('contract_text')
    if not contract_text:
        return "No contract text received", 400

    today = datetime.today().strftime("%B %d, %Y")

    class PDF(FPDF):
        def __init__(self):
            super().__init__()
            self.set_left_margin(15)
            self.set_right_margin(15)
            self.set_auto_page_break(auto=True, margin=15)

        def chapter_title(self, title):
            self.set_font("Courier", 'B', 14)
            self.multi_cell(0, 8, title)
            self.ln(1)

        def chapter_body(self, body):
            self.set_font("Courier", '', 11)
            usable_width = self.w - self.l_margin - self.r_margin
            self.multi_cell(usable_width, 6, body)
            self.ln(1)

        def signature_block(self, creator, brand, date):
            self.add_page()
            self.set_font("Courier", '', 11)
            self.ln(5)
            self.multi_cell(0, 6, "IN WITNESS WHEREOF, the parties have executed this agreement on the date below.\n")
            self.ln(4)

            self.cell(0, 6, "Creator:", ln=True)
            self.cell(60, 6, f"Name: {creator}")
            self.cell(0, 6, f"Date: {date}", ln=True)
            self.cell(60, 6, "Signature: _________________________", ln=True)

            self.ln(8)
            self.cell(0, 6, "Brand:", ln=True)
            self.cell(60, 6, f"Name: {brand}")
            self.cell(0, 6, f"Date: {date}", ln=True)
            self.cell(60, 6, "Signature: _________________________", ln=True)

    pdf = PDF()
    pdf.add_page()

    sections = contract_text.split("\n\n")
    for sec in sections:
        lines = sec.strip().split("\n")
        if not lines:
            continue
        pdf.chapter_title(lines[0])
        pdf.chapter_body("\n".join(lines[1:]))

    # Extract names from contract text
    creator_name = ""
    brand_name = ""
    for line in contract_text.split("\n"):
        if line.startswith("Creator:"):
            creator_name = line.replace("Creator:", "").strip()
        if line.startswith("Brand:"):
            brand_name = line.replace("Brand:", "").strip()

    pdf.signature_block(creator_name, brand_name, today)

    response = make_response(pdf.output(dest='S').encode('latin1'))
    response.headers['Content-Disposition'] = 'attachment; filename=ugc_contract.pdf'
    response.headers['Content-Type'] = 'application/pdf'
    return response



if __name__ == '__main__':
    app.run(debug=True)
