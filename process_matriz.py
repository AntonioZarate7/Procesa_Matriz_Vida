import pandas as pd
import re

# Cargar archivo
file_path = "Matriz_de_Insumos_Regresión 4.xlsx"
df = pd.read_excel(file_path, sheet_name="IMAGINA SER")

# Limpieza inicial
df_clean = df[df["ID_CASO"].notna()].copy()
df_clean["ID_CASO"] = df_clean["ID_CASO"].astype(int)

# ==========================
# COBERTURAS: DSALIAS1 -> columnas (nombre cobertura / "no")
# ==========================
def split_cov_cell(value):
    """
    Soporta celdas con varias coberturas separadas por salto de línea, ;, , o tab.
    Si la celda trae una sola, regresa lista con 1 elemento.
    """
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return []
    s = str(value).strip()
    if not s:
        return []
    parts = re.split(r"[\n;\t,]+", s)
    return [p.strip() for p in parts if p and p.strip()]

# Tomar ID_CASO + DSALIAS1
df_cov = df_clean[["ID_CASO", "DSALIAS1"]].copy()

# Si DSALIAS1 llegara a traer varias coberturas en una misma celda
df_cov["DSALIAS1"] = df_cov["DSALIAS1"].apply(split_cov_cell)
df_cov = df_cov.explode("DSALIAS1", ignore_index=True)

# Limpieza de textos
df_cov["DSALIAS1"] = df_cov["DSALIAS1"].astype(str).str.strip()
df_cov = df_cov[df_cov["DSALIAS1"].ne("") & df_cov["DSALIAS1"].ne("nan")]

# Evitar duplicados (mismo caso, misma cobertura)
df_cov = df_cov.drop_duplicates(subset=["ID_CASO", "DSALIAS1"])

# Tabla booleana: ID_CASO x cobertura
tab_bool = pd.crosstab(df_cov["ID_CASO"], df_cov["DSALIAS1"]).astype(bool)

# True -> nombre cobertura, False -> "no"
df_coberturas_wide = tab_bool.copy()
for col in df_coberturas_wide.columns:
    df_coberturas_wide[col] = df_coberturas_wide[col].map(lambda x, c=col: c if x else "NO")

# Para merge con tu matriz (TCID)
df_coberturas_wide = df_coberturas_wide.reset_index().rename(columns={"ID_CASO": "TCID"})
# ==========================
# FIN COBERTURAS
# ==========================

# Número de coberturas
df_num_coberturas = df_clean["ID_CASO"].value_counts().reset_index()
df_num_coberturas.columns = ["TCID", "NUM COBERTURAS"]
df_num_coberturas = df_num_coberturas.sort_values("TCID").reset_index(drop=True)

# Sexo
df_sexo = df_clean.groupby("ID_CASO")["SEXO_PROSPECTO"].first().reset_index()
df_sexo.columns = ["TCID", "SEXO"]

# Edad
df_edad = df_clean.groupby("ID_CASO")["EDAD_COTI"].first().reset_index()
df_edad.columns = ["TCID", "EDAD"]

# Ramo
col_ramo = [c for c in df_clean.columns if "RAMO" in c][0]
df_ramo = df_clean.groupby("ID_CASO")[col_ramo].first().reset_index()
df_ramo.columns = ["TCID", "PLAN"]

# Moneda
col_moneda = [c for c in df_clean.columns if "MONEDA" in c][0]
df_moneda = df_clean.groupby("ID_CASO")[col_moneda].first().reset_index()
df_moneda.columns = ["TCID", "MONEDA"]

# Plan
col_plan = [c for c in df_clean.columns if "PRODUCTO" in c][0]
df_plan = df_clean.groupby("ID_CASO")[col_plan].first().reset_index()
df_plan.columns = ["TCID", "PLANB"]

# Forma de pago
df_forma_pago = df_clean.groupby("ID_CASO")["FRECUENCIA_PAGO"].first().reset_index()
df_forma_pago.columns = ["TCID", "FORMA DE PAGO"]

# Suma Asegurada
df_suma = df_clean.groupby("ID_CASO")["SUMA_ASEGURADA"].first().reset_index()
df_suma.columns = ["TCID", "SUMA ASEGURADA"]
df_suma["SUMA ASEGURADA"] = df_suma["SUMA ASEGURADA"].apply(lambda x: str(int(x)) if pd.notnull(x) else "")

# Prima total anual
df_prima_esperada = df_clean.groupby("ID_CASO")["PRIMA_TOTAL_ANUAL_CONCENTRADA"].first().reset_index()
df_prima_esperada.columns = ["TCID", "PRIMA ESPERADA"]


###########################################################################################################
# Consolidar todos los datos en el orden deseado
df_resultado = df_num_coberturas
df_resultado["RUN"] = 0
df_resultado["FLUJO"] = "emision"
df_resultado["TIPO"] = "Vida"
df_resultado = df_resultado.merge(df_sexo, on="TCID")
df_resultado = df_resultado.merge(df_edad, on="TCID")
df_resultado = df_resultado.merge(df_ramo, on="TCID")
df_resultado = df_resultado.merge(df_moneda, on="TCID")
df_resultado = df_resultado.merge(df_plan, on="TCID")
df_resultado["FECHA SOLICITUD"] = "03032026"
df_resultado["FECHA EFECTO"] = "03032026"
df_resultado = df_resultado.merge(df_forma_pago, on="TCID")
df_resultado = df_resultado.merge(df_suma, on="TCID")
df_resultado["DNIC"] = ""

# >>> Agregar coberturas como columnas <<<
df_resultado = df_resultado.merge(df_coberturas_wide, on="TCID", how="left")

# Si algún TCID no trae coberturas (o quedó NaN), rellenar con "no"
cov_cols = [c for c in df_coberturas_wide.columns if c != "TCID"]
df_resultado[cov_cols] = df_resultado[cov_cols].fillna("no")
df_resultado = df_resultado.merge(df_prima_esperada, on="TCID")

###########################################################################################################
# Exportar
df_resultado.to_csv("matriz_vida.csv", index=False)
print("✅ Archivo 'matriz_vida.csv' generado con exito.")