import streamlit as st
import pandas as pd
import joblib

st.set_page_config(page_title="Predictor de rendimiento académico")
st.title("Predicción de rendimiento académico")
st.caption("Herramienta de apoyo al seguimiento docente. No es un diagnóstico definitivo.")

modelo = joblib.load("modelo_rendimiento.joblib")

st.subheader("Notas y asistencia")
c1, c2, c3 = st.columns(3)
G1 = c1.number_input("Nota periodo 1 (G1)", 0, 20, 10)
G2 = c2.number_input("Nota periodo 2 (G2)", 0, 20, 10)
absences = c3.number_input("Ausencias", 0, 100, 2)
asignatura = st.selectbox("Asignatura", ["Matematicas", "Portugues"])
failures = st.selectbox("Cursos desaprobados antes", [0, 1, 2, 3])
studytime = st.selectbox("Estudio semanal (1: <2h, 2: 2-5h, 3: 5-10h, 4: >10h)", [1, 2, 3, 4], index=1)

st.subheader("Datos del estudiante")
c1, c2, c3 = st.columns(3)
school = c1.selectbox("Escuela", ["GP", "MS"])
sex = c2.selectbox("Sexo", ["F", "M"])
age = c3.number_input("Edad", 15, 22, 16)
address = c1.selectbox("Zona (U: urbana, R: rural)", ["U", "R"])
higher = c2.selectbox("Quiere estudios superiores", ["yes", "no"])
internet = c3.selectbox("Internet en casa", ["yes", "no"])
romantic = c1.selectbox("Relación sentimental", ["no", "yes"])
traveltime = c2.selectbox("Tiempo de viaje a la escuela (1 a 4)", [1, 2, 3, 4])
health = c3.selectbox("Salud (1 a 5)", [1, 2, 3, 4, 5], index=4)

st.subheader("Familia")
c1, c2, c3 = st.columns(3)
famsize = c1.selectbox("Tamaño de familia (LE3: hasta 3, GT3: más de 3)", ["GT3", "LE3"])
Pstatus = c2.selectbox("Padres (T: juntos, A: separados)", ["T", "A"])
guardian = c3.selectbox("Apoderado", ["mother", "father", "other"])
Medu = c1.selectbox("Educación de la madre (0 a 4)", [0, 1, 2, 3, 4], index=2)
Fedu = c2.selectbox("Educación del padre (0 a 4)", [0, 1, 2, 3, 4], index=2)
famrel = c3.selectbox("Relación familiar (1 a 5)", [1, 2, 3, 4, 5], index=3)
Mjob = c1.selectbox("Trabajo de la madre", ["at_home", "health", "services", "teacher", "other"])
Fjob = c2.selectbox("Trabajo del padre", ["at_home", "health", "services", "teacher", "other"])
reason = c3.selectbox("Motivo de elegir la escuela", ["course", "home", "reputation", "other"])

st.subheader("Apoyo y hábitos")
c1, c2, c3 = st.columns(3)
schoolsup = c1.selectbox("Apoyo extra de la escuela", ["no", "yes"])
famsup = c2.selectbox("Apoyo educativo de la familia", ["yes", "no"])
paid = c3.selectbox("Clases particulares pagadas", ["no", "yes"])
activities = c1.selectbox("Actividades extracurriculares", ["no", "yes"])
nursery = c2.selectbox("Asistió a guardería", ["yes", "no"])
freetime = c3.selectbox("Tiempo libre (1 a 5)", [1, 2, 3, 4, 5], index=2)
goout = c1.selectbox("Salidas con amigos (1 a 5)", [1, 2, 3, 4, 5], index=2)
Dalc = c2.selectbox("Alcohol entre semana (1 a 5)", [1, 2, 3, 4, 5])
Walc = c3.selectbox("Alcohol fin de semana (1 a 5)", [1, 2, 3, 4, 5], index=1)

if st.button("Predecir nivel de rendimiento"):
    datos = pd.DataFrame([{
        "school": school, "sex": sex, "age": age, "address": address,
        "famsize": famsize, "Pstatus": Pstatus, "Medu": Medu, "Fedu": Fedu,
        "Mjob": Mjob, "Fjob": Fjob, "reason": reason, "guardian": guardian,
        "traveltime": traveltime, "studytime": studytime, "failures": failures,
        "schoolsup": schoolsup, "famsup": famsup, "paid": paid,
        "activities": activities, "nursery": nursery, "higher": higher,
        "internet": internet, "romantic": romantic, "famrel": famrel,
        "freetime": freetime, "goout": goout, "Dalc": Dalc, "Walc": Walc,
        "health": health, "absences": absences, "G1": G1, "G2": G2,
        "asignatura": asignatura,
    }])
    pred = modelo.predict(datos)[0]
    probas = pd.Series(modelo.predict_proba(datos)[0], index=modelo.classes_)

    st.subheader(f"Rendimiento estimado: {pred}")
    if pred == "Bajo":
        st.warning("Se recomienda seguimiento y acompañamiento académico.")
    elif pred == "Medio":
        st.info("Se recomienda monitoreo regular.")
    else:
        st.success("Desempeño satisfactorio.")
    st.bar_chart(probas)