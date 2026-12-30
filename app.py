from datetime import datetime, timedelta
from flask import Flask, jsonify, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash
from database import get_db, init_db

app = Flask(__name__)
app.secret_key = "library-reservation-secret-key"

# Create database tables and sample data when the app starts
init_db()


def current_time_str():
    """tarih ve saati SQLite in metin formatina cevirir."""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


@app.route("/")
def index():
    """kullanici giris yapmamissa login sayfasina yonlendirir."""
    if "student_id" not in session:
        return redirect(url_for("login"))
    return render_template("index.html", student_name=session["student_name"])


@app.route("/login", methods=["GET", "POST"])
def login():
    """Kullanici giris yaptiysa """
    error = None

    if request.method == "POST":
        student_no = request.form.get("student_no", "").strip()
        password = request.form.get("password", "")
        #gelen student no ve passwordu alip bosluklari sil

        conn = get_db()
        student = conn.execute(
            "SELECT * FROM students WHERE student_no = ?", (student_no,)
        ).fetchone()
        conn.close()
        #veritabaninda bu ogrenci numarasina sahip kisiyi ara.

        if student and check_password_hash(student["password_hash"], password):
            session["student_id"] = student["id"]
            session["student_no"] = student["student_no"]
            session["student_name"] = student["name"]
            return redirect(url_for("index"))
        else:
            error = "Öğrenci numarası veya şifre hatalı."

    return render_template("login.html", error=error)


@app.route("/logout")
def logout():
    """oturumdaki tum bilgileri temizle ve giris sayfasina don."""
    session.clear()
    return redirect(url_for("login"))


@app.route("/api/desks")
def get_desks():
    """eger giris yapilmamissa hata ver """
    if "student_id" not in session:
        return jsonify({"error": "Giriş yapmalısınız."}), 401

    now = current_time_str()
    student_id = session["student_id"]

    conn = get_db()
    desks = conn.execute("SELECT * FROM desks ORDER BY desk_number").fetchall()
    active_reservations = conn.execute(
        """
        SELECT r.*, d.desk_number, d.zone
        FROM reservations r
        JOIN desks d ON r.desk_id = d.id
        WHERE r.status = 'active' AND r.end_time > ?
        """,
        (now,),
    ).fetchall()
    conn.close()

    # hangi masada kimin rezervasyonu olduguna bakmak icin 
    reserved_by_desk = {}
    my_reservation = None

    for res in active_reservations:
        reserved_by_desk[res["desk_id"]] = {
            "student_id": res["student_id"],
            "end_time": res["end_time"][11:16],  
        }
        if res["student_id"] == student_id:
            my_reservation = {
                "id": res["id"],
                "desk_id": res["desk_id"],
                "desk_number": res["desk_number"],
                "zone": res["zone"],
                "start_time": res["start_time"][11:16],
                "end_time": res["end_time"][11:16],
            }

    desk_list = []
    occupied_count = 0
    # masa rezerve mi 
    for desk in desks:
        res_info = reserved_by_desk.get(desk["id"])
        is_reserved = res_info is not None
        is_mine = is_reserved and res_info["student_id"] == student_id

        if is_reserved:
            occupied_count += 1

        desk_list.append(
            {
                "id": desk["id"],
                "desk_number": desk["desk_number"],
                "zone": desk["zone"],
                "is_reserved": is_reserved,
                "is_mine": is_mine,
                "until": res_info["end_time"] if is_reserved else None,
            }
        )
    # doluluk yuzdesini hesapla ve yuvarla
    total_desks = len(desk_list)
    occupancy_percent = round((occupied_count / total_desks) * 100) if total_desks else 0
    # tum verileri json formatinda javascripte gonder
    return jsonify(
        {
            "desks": desk_list,
            "total_desks": total_desks,
            "occupied_count": occupied_count,
            "occupancy_percent": occupancy_percent,
            "my_reservation": my_reservation,
        }
    )


@app.route("/api/reserve", methods=["POST"])
def reserve_desk():
    """rezerve yapilabilecek saatler: 1,2,3,4,5,6"""
    if "student_id" not in session:
        return jsonify({"error": "Giriş yapmalısınız."}), 401

    data = request.get_json() or {}
    desk_id = data.get("desk_id")
    duration = data.get("duration")

    if not isinstance(desk_id, int) or duration not in (1, 2, 3,4,5,6):
        return jsonify({"error": "Geçerli bir masa ve süre (1-6 saat) seçin."}), 400

    now_dt = datetime.now()
    now_str = now_dt.strftime("%Y-%m-%d %H:%M:%S")
    end_str = (now_dt + timedelta(hours=duration)).strftime("%Y-%m-%d %H:%M:%S")
    student_id = session["student_id"]

    conn = get_db()

    # ogrencinin aktif rezervasyonu var mi 
    existing_student_res = conn.execute(
        "SELECT id FROM reservations WHERE student_id = ? AND status = 'active' AND end_time > ?",
        (student_id, now_str),
    ).fetchone()
    if existing_student_res:
        conn.close()
        return jsonify({"error": "Zaten aktif bir rezervasyonunuz bulunuyor."}), 400

    # secilen masa veritabaninda var mi 
    desk = conn.execute("SELECT * FROM desks WHERE id = ?", (desk_id,)).fetchone()
    if not desk:
        conn.close()
        return jsonify({"error": "Masa bulunamadı."}), 404
    #secilen masa bos mu 
    existing_desk_res = conn.execute(
        "SELECT id FROM reservations WHERE desk_id = ? AND status = 'active' AND end_time > ?",
        (desk_id, now_str),
    ).fetchone()
    if existing_desk_res:
        conn.close()
        return jsonify({"error": "Bu masa şu anda dolu."}), 400
    #tum kontrollerden gecerse eger rezervasyonu veritabanina ekle 
    conn.execute(
        """
        INSERT INTO reservations (student_id, desk_id, start_time, end_time, status)
        VALUES (?, ?, ?, ?, 'active')
        """,
        (student_id, desk_id, now_str, end_str),
    )
    conn.commit()
    conn.close()

    return (
        jsonify(
            {
                "message": f"Masa {desk['desk_number']} saat {end_str[11:16]}'e kadar rezerve edildi."
            }
        ),
        201,
    )


@app.route("/api/cancel", methods=["POST"])
def cancel_reservation():
    """suresi dolmamis aktif rezervasyonu sil"""
    if "student_id" not in session:
        return jsonify({"error": "Giriş yapmalısınız."}), 401

    now_str = current_time_str()
    student_id = session["student_id"]

    conn = get_db()
    cursor = conn.execute(
        """
        UPDATE reservations
        SET status = 'cancelled'
        WHERE student_id = ? AND status = 'active' AND end_time > ?
        """,
        (student_id, now_str),
    )
    conn.commit()
    conn.close()

    if cursor.rowcount == 0:
        return jsonify({"error": "İptal edilecek aktif rezervasyon bulunamadı."}), 404

    return jsonify({"message": "Rezervasyonunuz iptal edildi."})


if __name__ == "__main__":
    app.run(debug=True, port=5000)
