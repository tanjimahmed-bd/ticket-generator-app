from flask import Flask, render_template, request, make_response
from fpdf import FPDF
import random
import string
from datetime import datetime
import os

# অ্যাপের সম্পূর্ণ পাথ (Absolute Path) সেট করা
BASE_DIR = os.path.abspath(os.path.dirname(__file__))

app = Flask(__name__)

# --- অটো জেনারেটর ফাংশন ---
def generate_pnr():
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))

def generate_ticket_number():
    return str(random.randint(1000000000000, 9999999999999))

def generate_booking_id():
    return f"FB-RW{random.randint(1000000000, 9999999999)}"

# --- তারিখ ফরম্যাট করার হেল্পার ফাংশন ---
def format_date(date_string, format_type):
    if not date_string: return "", ""
    try:
        date_obj = datetime.strptime(date_string, '%Y-%m-%dT%H:%M')
        if format_type == 'date':
            return date_obj.strftime('%a, %d %b')
        if format_type == 'time':
            return date_obj.strftime('%I:%M %p')
    except ValueError:
        return date_string, ""

def get_issue_date():
    return datetime.now().strftime('%a, %d %b, %y')

# --- PDF তৈরির নতুন ডিজাইন ফাংশন (Gozayaan Style) ---
def create_ticket_pdf(data):
    
    pdf = FPDF(orientation='P', unit='mm', format='A4')
    pdf.add_page()
    pdf.set_font("Arial", size=10)
    
    HEADER_BG_COLOR = (242, 242, 242)
    
    pdf.set_font("Arial", 'B', 14)
    pdf.cell(0, 10, "E-Ticket", 0, 1, 'L')
    pdf.ln(5)

    # --- সেকশন ১: প্যাসেঞ্জার ইনফরমেশন ---
    pdf.set_font("Arial", 'B', 11)
    pdf.cell(0, 8, "Passenger Information", 0, 1, 'L')
    
    pdf.set_font("Arial", 'B', 8)
    pdf.set_fill_color(*HEADER_BG_COLOR)
    pdf.cell(35, 7, "Name", 0, 0, 'L', fill=True)
    pdf.cell(30, 7, "Passenger Type", 0, 0, 'L', fill=True)
    pdf.cell(35, 7, "e-Ticket Number", 0, 0, 'L', fill=True)
    pdf.cell(25, 7, "Airline Pnr", 0, 0, 'L', fill=True)
    pdf.cell(35, 7, "Booking ID", 0, 0, 'L', fill=True)
    pdf.cell(30, 7, "Ticket Issue Date", 0, 1, 'L', fill=True)
    
    pdf.set_font("Arial", '', 9)
    pdf.cell(35, 7, data['passenger_name'], 0, 0, 'L')
    pdf.cell(30, 7, data['passenger_type'], 0, 0, 'L')
    pdf.cell(35, 7, data['ticket_number'], 0, 0, 'L')
    pdf.cell(25, 7, data['pnr'], 0, 0, 'L')
    pdf.cell(35, 7, data['booking_id'], 0, 0, 'L')
    pdf.cell(30, 7, data['issue_date'], 0, 1, 'L')
    pdf.ln(10)

    # --- সেকশন ২: টিকেট ইটিনেরারি ---
    pdf.set_font("Arial", 'B', 11)
    pdf.cell(0, 8, "Ticket Itinerary", 0, 1, 'L')
    pdf.ln(2)

    pdf.set_font("Arial", 'B', 16)
    pdf.cell(130, 10, f"{data['departure_city_short']} -> {data['arrival_city_short']}", 0, 0, 'L')
    
    
    # --- !! শুরু: স্মার্ট লোগো খোঁজার কোড (শুধু লোগো, বড়) ---
    base_logo_name = data['airline_base_filename']
    logo_path = "" # খালি পাথ
    logo_type = "" # খালি টাইপ
    extensions_to_try = ['.jpg', '.png', '.jpeg']
    
    for ext in extensions_to_try:
        temp_path = os.path.join(BASE_DIR, 'static', 'logos', base_logo_name + ext)
        if os.path.exists(temp_path):
            logo_path = temp_path
            logo_type = ext.replace('.', '').upper()
            break 
            
    if logo_path: # যদি লোগো খুঁজে পায়
        try:
            if logo_type == 'JPG': logo_type = 'JPEG'
            
            # --- !! পরিবর্তন এখানে !! ---
            logo_width = 45  # লোগোর প্রস্থ 30 থেকে 45 করা হলো
            
            # লোগোটিকে ডানদিকে অ্যালাইন করার জন্য x পজিশন গণনা
            # মোট প্রস্থ 210mm, মার্জিন 10mm, তাই ডান মার্জিন 200mm এ।
            # লোগো শুরু হবে = 200mm - 45mm = 155mm
            logo_x_position = 200 - logo_width 
            
            # লোগো আঁকা (y-2 দিয়ে একটু উপরে ওঠানো হলো)
            pdf.image(logo_path, x=logo_x_position, y=pdf.get_y()-2, w=logo_width, type=logo_type)
            
            # লেখার সেলটি সরানো হয়েছে, কিন্তু লাইন ব্রেক (ln=1) দরকার
            pdf.cell(0, 10, "", 0, 1, 'L') # খালি সেল শুধু লাইন ব্রেক করার জন্য
            
        except Exception as e:
            print(f"--- DEBUG: FPDF Error rendering image: {e}")
            pdf.cell(0, 10, "", 0, 1, 'L') # এরর হলেও লাইন ব্রেক
    else:
        # লোগো না পেলেও লাইন ব্রেক
        print(f"--- DEBUG: No suitable logo file found for base name: {base_logo_name}")
        pdf.cell(0, 10, "", 0, 1, 'L') # খালি সেল শুধু লাইন ব্রেক করার জন্য
    # --- !! শেষ: স্মার্ট লোগো খোঁজার কোড ---
        
    pdf.ln(5) # সেকশনের পর গ্যাপ

    # --- মূল ফ্লাইট টেবিল ---
    pdf.set_font("Arial", 'B', 8)
    pdf.set_fill_color(*HEADER_BG_COLOR)
    pdf.cell(30, 7, "Date", 0, 0, 'L', fill=True)
    pdf.cell(25, 7, "Time", 0, 0, 'L', fill=True)
    pdf.cell(50, 7, "Flight Info", 0, 0, 'L', fill=True)
    pdf.cell(30, 7, "Flight Time", 0, 0, 'L', fill=True)
    pdf.cell(25, 7, "Flight Number", 0, 0, 'L', fill=True)
    pdf.cell(30, 7, "Baggage", 0, 1, 'L', fill=True)

    cell_height = 7
    double_height = cell_height * 2
    start_y = pdf.get_y()

    # --- লাইন ১: Departure Info ---
    pdf.cell(30, cell_height, data['departure_date'], 0, 0, 'L') 
    pdf.cell(25, cell_height, data['departure_time'], 0, 0, 'L')
    pdf.cell(50, cell_height, f"Departs: {data['departure_city']}", 0, 0, 'L')
    pdf.cell(30, double_height, data['flight_time'], 0, 0, 'L')
    pdf.set_font("Arial", 'B', 10)
    pdf.cell(25, cell_height, data['flight_no'], 0, 0, 'L')
    pdf.set_font("Arial", '', 9)
    pdf.cell(30, double_height, data['baggage'], 0, 0, 'L')

    # --- লাইন ২: Arrival Info ---
    pdf.set_y(start_y + cell_height)
    pdf.cell(30, cell_height, data['arrival_date'], 0, 0, 'L')
    pdf.cell(25, cell_height, data['arrival_time'], 0, 0, 'L')
    pdf.cell(50, cell_height, f"Lands in: {data['arrival_city']}", 0, 0, 'L')
    pdf.set_x(145) # Col 5 start
    pdf.cell(25, cell_height, data['cabin_class'], 0, 0, 'L')
    
    pdf.set_y(start_y + double_height)
    pdf.ln(10) # সেকশনের পর গ্যাপ

    # --- সেকশন ৩: অ্যাড-অনস (Hardcoded) ---
    pdf.set_font("Arial", 'B', 11)
    pdf.cell(0, 8, "Add-ons", 0, 1, 'L')
    
    pdf.set_font("Arial", 'B', 8)
    pdf.set_fill_color(*HEADER_BG_COLOR)
    pdf.cell(60, 7, "Items", 0, 0, 'L', fill=True)
    pdf.cell(30, 7, "Unit", 0, 1, 'L', fill=True)
    
    pdf.set_font("Arial", '', 9)
    pdf.cell(60, 7, "Baggage Protection", 0, 0, 'L')
    pdf.cell(30, 7, "1 Traveler", 0, 1, 'L')
    pdf.cell(60, 7, "Passenger Insurance", 0, 0, 'L')
    pdf.cell(30, 7, "1 Traveler", 0, 1, 'L')
    
    # PDF আউটপুট তৈরি
    return pdf.output(dest='S').encode('latin-1', 'replace')


# --- Flask রুট (URL) ---
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/generate-ticket', methods=['POST'])
def generate_ticket():
    if request.method == 'POST':
        form_data = request.form
        
        dep_date, dep_time = format_date(form_data.get('departure_time'), 'date'), format_date(form_data.get('departure_time'), 'time')
        arr_date, arr_time = format_date(form_data.get('arrival_time'), 'date'), format_date(form_data.get('arrival_time'), 'time')

        # ২. ডেটা ডিকশনারি তৈরি করা
        data = {
            'passenger_name': form_data.get('passenger_name'),
            'passenger_type': form_data.get('passenger_type'),
            'airline': form_data.get('airline'),
            'flight_no': form_data.get('flight_no'),
            'cabin_class': form_data.get('cabin_class'),
            'departure_city': form_data.get('departure_city'),
            'arrival_city': form_data.get('arrival_city'),
            'flight_time': form_data.get('flight_time'),
            'baggage': form_data.get('baggage'),
            
            'departure_city_short': form_data.get('departure_city').split('(')[-1].replace(')',''),
            'arrival_city_short': form_data.get('arrival_city').split('(')[-1].replace(')',''),
            
            'departure_date': dep_date,
            'departure_time': dep_time,
            'arrival_date': arr_date,
            'arrival_time': arr_time,
            
            'pnr': generate_pnr(),
            'ticket_number': generate_ticket_number(),
            'booking_id': generate_booking_id(),
            'issue_date': get_issue_date(),
            
            # এখানে এক্সটেনশন (.jpg) বাদ দেওয়া আছে
            'airline_base_filename': form_data.get('airline').replace(' ', '_')
        }
        
        pdf_bytes = create_ticket_pdf(data)
        
        response = make_response(pdf_bytes)
        response.headers['Content-Type'] = 'application/pdf'
        response.headers['Content-Disposition'] = f'attachment; filename=E-Ticket_{data["pnr"]}.pdf'
        
        return response

if __name__ == '__main__':
    app.run(debug=True)