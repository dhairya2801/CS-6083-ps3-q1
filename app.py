from flask import Flask, request, render_template_string
import psycopg2
import psycopg2.extras

app = Flask(__name__)

DB_CONFIG = {
    'dbname': 'airline_db',
    'user': 'postgres',
    'password': '<enter your db password>', 
    'host': 'localhost',
    'port': '5432'
}

def get_db_connection():
    conn = psycopg2.connect(**DB_CONFIG)
    return conn

INDEX_TEMPLATE = '''
<!DOCTYPE html>
<html>
<head><title>Flight Search</title></head>
<body>
    <h2>Search for Flights</h2>
    <form action="/flights" method="POST">
        <label>Origin Airport Code:</label><br>
        <input type="text" name="origin_code" required><br><br>
        
        <label>Destination Airport Code:</label><br>
        <input type="text" name="dest_code" required><br><br>
        
        <label>Start Date:</label><br>
        <input type="date" name="start_date" required><br><br>
        
        <label>End Date:</label><br>
        <input type="date" name="end_date" required><br><br>
        
        <input type="submit" value="Search Flights">
    </form>
</body>
</html>
'''

FLIGHTS_TEMPLATE = '''
<!DOCTYPE html>
<html>
<head><title>Available Flights</title></head>
<body>
    <h2>Available Flights</h2>
    <table border="1" cellpadding="5">
        <tr>
            <th>Flight Number</th>
            <th>Departure Date</th>
            <th>Origin</th>
            <th>Destination</th>
            <th>Departure Time (GMT)</th>
        </tr>
        {% for flight in flights %}
        <tr>
            <td><a href="/flight_details/{{ flight['flight_number'] }}/{{ flight['departure_date'] }}">{{ flight['flight_number'] }}</a></td>
            <td>{{ flight['departure_date'] }}</td>
            <td>{{ flight['origin_code'] }}</td>
            <td>{{ flight['dest_code'] }}</td>
            <td>{{ flight['departure_time'] }}</td>
        </tr>
        {% else %}
        <tr><td colspan="5">No flights found for this route and date range.</td></tr>
        {% endfor %}
    </table>
    <br>
    <a href="/">Back to Search</a>
</body>
</html>
'''

DETAILS_TEMPLATE = '''
<!DOCTYPE html>
<html>
<head><title>Flight Details</title></head>
<body>
    <h2>Flight Details for {{ flight_number }} on {{ departure_date }}</h2>
    {% if details %}
        <p><strong>Total Capacity:</strong> {{ details['capacity'] }} seats</p>
        <p><strong>Available Seats:</strong> {{ details['available_seats'] }} seats</p>
    {% else %}
        <p>Could not load details for this flight.</p>
    {% endif %}
    <br>
    <a href="/">Back to Search</a>
</body>
</html>
'''

@app.route('/')
def index():
    return render_template_string(INDEX_TEMPLATE)

@app.route('/flights', methods=['POST'])
def flights():
    origin = request.form['origin_code']
    dest = request.form['dest_code']
    start_date = request.form['start_date']
    end_date = request.form['end_date']
    
    conn = get_db_connection()
    cursor = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
    
    query = '''
        SELECT f.flight_number, f.departure_date, fs.origin_code, fs.dest_code, fs.departure_time
        FROM flight f
        JOIN flightservice fs ON f.flight_number = fs.flight_number
        WHERE fs.origin_code = %s AND fs.dest_code = %s
          AND f.departure_date BETWEEN %s AND %s
    '''
    cursor.execute(query, (origin, dest, start_date, end_date))
    flights_data = cursor.fetchall()
    
    cursor.close()
    conn.close()
    
    return render_template_string(FLIGHTS_TEMPLATE, flights=flights_data)

@app.route('/flight_details/<flight_number>/<departure_date>')
def flight_details(flight_number, departure_date):
    conn = get_db_connection()
    cursor = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
    
    query = '''
        SELECT a.capacity,
               (a.capacity - (
                   SELECT COUNT(*) 
                   FROM booking b 
                   WHERE b.flight_number = f.flight_number 
                     AND b.departure_date = f.departure_date
               )) AS available_seats
        FROM flight f
        JOIN aircraft a ON f.plane_type = a.plane_type
        WHERE f.flight_number = %s AND f.departure_date = %s
    '''
    cursor.execute(query, (flight_number, departure_date))
    details = cursor.fetchone()
    
    cursor.close()
    conn.close()
    
    return render_template_string(DETAILS_TEMPLATE, 
                                  flight_number=flight_number, 
                                  departure_date=departure_date, 
                                  details=details)

if __name__ == '__main__':
    app.run(debug=True)
