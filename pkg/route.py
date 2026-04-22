from flask import render_template,redirect,request,flash,url_for
from pkg import app
import mysql.connector

def db_connection():
    conn = mysql.connector.connect(
       host="localhost",
       user="root",
       password="",
       database="bincom_test"
    )

    return conn


@app.route("/question1/", methods=["GET", "POST"])
def question1():
    conn = db_connection()
    cur = conn.cursor(dictionary=True)

    cur.execute("""
    SELECT DISTINCT pu.uniqueid, pu.polling_unit_name
    FROM polling_unit pu
    JOIN announced_pu_results apr
        ON pu.uniqueid = apr.polling_unit_uniqueid
    ORDER BY pu.polling_unit_name
    """)
    polling_units = cur.fetchall()
    selected_unit = None
    results = []

    if request.method == "POST":
        selected_unit = request.form.get("polling_unit_id")

        if selected_unit:
            sql = """
            SELECT party_abbreviation, party_score
            FROM announced_pu_results
            WHERE polling_unit_uniqueid = %s
            """
            cur.execute(sql, (selected_unit,))
            results = cur.fetchall()

    cur.close()
    conn.close()

    return render_template(
        "bincom_questions/question1.html",
        polling_units=polling_units,
        results=results,
        selected_unit=selected_unit
    )

@app.route("/question2/",methods=["GET","POST"])
def question2():
    conn = db_connection()
    cur = conn.cursor(dictionary=True)

    cur.execute(
        """
        SELECT DISTINCT lga_id,lga_name FROM lga
        ORDER BY lga_name
        """
    )

    lgas= cur.fetchall()

    selected_lga = None

    results = []

    if request.method == "POST":
        selected_lga = request.form.get("lga_id")

        if selected_lga:
            sql = """
            SELECT DISTINCT apr.party_abbreviation, SUM(apr.party_score) AS total_score
            FROM announced_pu_results apr
            JOIN polling_unit pu
                ON pu.uniqueid = apr.polling_unit_uniqueid
            WHERE pu.lga_id = %s
            GROUP BY apr.party_abbreviation
            ORDER BY total_score DESC
            """
            cur.execute(sql, (selected_lga,))
            results = cur.fetchall()

    cur.close()
    conn.close()   
            
    return render_template(
         "bincom_questions/question2.html",
         lgas=lgas,
         selected_lga =selected_lga,
         results=results
    )

@app.route("/question3/",methods=["GET","POST"])
def question3():
    conn = db_connection()
    cur = conn.cursor(dictionary=True)

    # fetch lga
    cur.execute(
        """
        SELECT DISTINCT lga_id,lga_name FROM
        lga ORDER BY lga_name
        """
    )
    lgas= cur.fetchall()


    # fetch ward
    cur.execute(
        """
            SELECT DISTINCT ward_id,ward_name
            FROM ward ORDER BY ward_name
        """
    )

    wards= cur.fetchall()

    # fetch parties

    cur.execute(
        """
        SELECT DISTINCT party_abbreviation
        FROM announced_pu_results
        ORDER BY party_abbreviation
        """
    )

    parties= cur.fetchall()

    if request.method == "POST":
        polling_unit_name = request.form.get("polling_unit_name")
        ward_id = request.form.get("ward_id",type=int)
        polling_unit_description = request.form.get("polling_unit_description")
        lga_id= request.form.get("lga_id",type=int)
        entered_by_user ="daniel"
        user_ip_address = request.remote_addr

        cur.execute("SELECT COALESCE(MAX(polling_unit_id), 0) + 1 AS next_id FROM polling_unit")
        next_polling_unit_id =cur.fetchall("next_id")

        cur.execute("""
            INSERT INTO polling_unit (
                polling_unit_id,
                ward_id,
                lga_id,
                uniquewardid,
                polling_unit_number,
                polling_unit_name,
                polling_unit_description,
                entered_by_user,
                date_entered,
                user_ip_address
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, NOW(), %s)
        """,(
            next_polling_unit_id,
            ward_id,
            lga_id,
            ward_id,
            str(next_polling_unit_id),
            polling_unit_name,
            polling_unit_description,
            entered_by_user,
            user_ip_address
        ))

        new_polling_unit_uniqueid = cur.lastrowid

         # insert results for all parties
        for party in parties:
            party_name = party["party_abbreviation"]
            party_score = request.form.get(f"score_{party_name}", type=int)

            if party_score is None:
                party_score = 0

            cur.execute("""
                INSERT INTO announced_pu_results (
                    polling_unit_uniqueid,
                    party_abbreviation,
                    party_score,
                    entered_by_user,
                    date_entered,
                    user_ip_address
                )
                VALUES (%s, %s, %s, %s, NOW(), %s)
            """, (
                new_polling_unit_uniqueid,
                party_name,
                party_score,
                entered_by_user,
                user_ip_address
            ))



        conn.commit()
        flash("New polling unit and results saved successfully.", "success")

        cur.close()
        conn.close()

        return redirect(url_for("question3"))

    cur.close()
    conn.close()

    return render_template("bincom_questions/question3.html", lgas=lgas, wards=wards, parties=parties)

