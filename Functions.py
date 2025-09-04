import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import PatternFill

def create_colored_data_presence_matrices(df, municipio_col, fecha_col, variable_cols, output_excel, datetime_format='%B %Y'):
    """
    Crea hojas en un archivo Excel con matrices de presencia de datos (verde para datos, rojo para faltantes).
    Variables con el mismo patrón de disponibilidad se agrupan en la misma hoja.
    
    Args:
        df (pd.DataFrame): Dataset con columnas específicas.
        municipio_col (str): Nombre de la columna que representa los municipios.
        fecha_col (str): Nombre de la columna que representa las fechas.
        variable_cols (list): Lista de nombres de columnas que representan las variables a analizar.
        output_excel (str): Ruta del archivo Excel donde se guardará la información.
        datetime_format (str): Formato de las fechas para convertirlas a datetime (por defecto '%B %Y').
    """

    green_fill = PatternFill(start_color="99FF99", end_color="99FF99", fill_type="solid")
    red_fill = PatternFill(start_color="FF9999", end_color="FF9999", fill_type="solid")

    try:
        book = load_workbook(output_excel)  
    except FileNotFoundError:
        book = None  


    df[fecha_col] = pd.to_datetime(df[fecha_col], format=datetime_format, errors='coerce')


    df = df.dropna(subset=[fecha_col])


    df = df.sort_values(by=fecha_col)

    # Diccionario para agrupar variables por patrón de disponibilidad
    availability_patterns = {}

    for variable_col in variable_cols:
        # Crear una matriz de disponibilidad (1 = hay dato, 0 = falta dato)
        presence_matrix = df.pivot_table(
            index=fecha_col,
            columns=municipio_col,
            values=variable_col,
            aggfunc=lambda x: 1 if x.notna().any() else 0,
            fill_value=0
        )

        pattern_tuple = tuple(map(tuple, presence_matrix.values))  

        # Agrupar variables con el mismo patrón de disponibilidad
        if pattern_tuple not in availability_patterns:
            availability_patterns[pattern_tuple] = {
                "matrix": presence_matrix,
                "variables": [variable_col]
            }
        else:
            availability_patterns[pattern_tuple]["variables"].append(variable_col)


    with pd.ExcelWriter(output_excel, engine='openpyxl', mode='a' if book else 'w') as writer:
        if book:
            writer.book = book  

        for i, (pattern, data) in enumerate(availability_patterns.items()):
            sheet_name = f"Tipo_{i+1}"  

            
            data["matrix"].to_excel(writer, sheet_name=sheet_name)

    
    book = load_workbook(output_excel)

    for sheet_name, data in zip(book.sheetnames, availability_patterns.values()):
        sheet = book[sheet_name]

       
        for row in sheet.iter_rows(min_row=2, min_col=2):  
            for cell in row:
                cell.fill = green_fill if cell.value == 1 else red_fill

        
        last_row = sheet.max_row + 2 

       
        sheet[f"A{last_row}"] = "Variables con este patrón:"
        for idx, var in enumerate(data["variables"], start=last_row + 1):
            sheet[f"A{idx}"] = var  


    book.save(output_excel)

  
    print(f"Se generó el archivo Excel '{output_excel}' con {len(availability_patterns)} hojas agrupadas por patrones de disponibilidad.")












def rename_columns(df, exclude_vars, variable_dict, start_index=None):
    """
    Renombra las columnas de un DataFrame según el formato 'var_x', actualiza un diccionario de mapeo
    y permite excluir ciertas variables de la recodificación.
    
    Args:
        df (pd.DataFrame): El DataFrame a procesar.
        exclude_vars (list): Lista de columnas a excluir del renaming.
        variable_dict (dict): Diccionario que almacena el mapeo de nombres originales a nuevos nombres.
        start_index (int, optional): Índice inicial para el renaming. Si no se especifica, se continúa desde el diccionario.
    
    Returns:
        pd.DataFrame: DataFrame con las columnas renombradas.
        dict: Diccionario actualizado con los nuevos nombres.
    """
    import pandas as pd
    

    if start_index is None:
        start_index = len(variable_dict) + 1
    
    new_column_names = {}
    for col in df.columns:
        if col in exclude_vars:
            new_column_names[col] = col  
        else:
            new_var_name = f"var_{start_index}"
            new_column_names[col] = new_var_name
            variable_dict[new_var_name] = col  
            start_index += 1
    

    df = df.rename(columns=new_column_names)
    return df, variable_dict







import pandas as pd
import numpy as np
from scipy.interpolate import interp1d

def interpolar_datos(df, var_temporal, var_grupo, variables, metodo='cubic'):
    """
    Interpola datos faltantes en un DataFrame por grupos definidos por una variable.
    
    :param df: DataFrame de entrada.
    :param var_temporal: Nombre de la variable temporal.
    :param var_grupo: Nombre de la variable por la que hacer grupos (ej. Municipio, Provincia).
    :param variables: Lista de variables a interpolar.
    :param metodo: Método de interpolación ('linear', 'cubic', etc.).
    :return: DataFrame con las interpolaciones realizadas.
    """
    df = df.copy()
    df[var_temporal] = pd.to_datetime(df[var_temporal])  
    df = df.sort_values(by=[var_grupo, var_temporal]) 
    
    for variable in variables:
        df[variable] = df.groupby(var_grupo)[variable].apply(lambda group: group.interpolate(method=metodo))
    
    return df














import pandas as pd
import numpy as np

def imputar_espacialmente_por_similitud(df, variables, espacio, tiempo):
    """
    Imputa valores faltantes en múltiples variables utilizando la serie de la unidad espacial más similar.

    Parámetros:
    df        -> DataFrame de pandas con los datos.
    variables -> Lista de nombres de las variables a imputar.
    espacio   -> Columna que representa la unidad espacial (ej. 'Municipio', 'Provincia').
    tiempo    -> Columna que representa el tiempo (ej. 'Código mes', 'Año').

    Retorna:
    df_imputado  -> DataFrame con los valores imputados.
    df_matches   -> DataFrame con los multiplicadores y municipios asociados para cada variable y espacio.
    """
    df = df.copy()
    
    if not np.issubdtype(df[tiempo].dtype, np.datetime64):
        df[tiempo] = pd.to_datetime(df[tiempo], errors='coerce')

    registros = []  
    
    for var in variables:
        
        espacios_con_datos = df.groupby(espacio)[var].apply(lambda x: x.notna().any())
        espacios_con_datos = espacios_con_datos[espacios_con_datos].index.tolist()
        
        
        espacios_con_missings = df.groupby(espacio)[var].apply(lambda x: x.isna().any())
        espacios_con_missings = espacios_con_missings[espacios_con_missings].index.tolist()
        
        
        espacios_sin_missings = [e for e in espacios_con_datos if e not in espacios_con_missings]
        
        for espacio_miss in espacios_con_missings:
            
            serie_miss = df[df[espacio] == espacio_miss].set_index(tiempo)[var]
            
            mejor_similitud = -1
            mejor_espacio = None
            mejor_multiplicador = np.nan
            
            for espacio_ref in espacios_sin_missings:
               
                serie_ref = df[df[espacio] == espacio_ref].set_index(tiempo)[var]
                
                
                df_comparacion = pd.concat([serie_miss, serie_ref], axis=1, keys=["miss", "ref"]).dropna()

                if df_comparacion.empty:
                    continue  
                
               
                correlacion = df_comparacion.corr().loc["miss", "ref"]
                
                
                if correlacion > mejor_similitud:
                    mejor_similitud = correlacion
                    mejor_espacio = espacio_ref
                    mejor_multiplicador = (df_comparacion["miss"] / df_comparacion["ref"]).mean()

            
            if mejor_espacio:
                registros.append({
                    "Variable": var,
                    "Espacio con missing": espacio_miss,
                    "Espacio de referencia": mejor_espacio,
                    "Multiplicador": mejor_multiplicador
                })


                idx_missings = (df[espacio] == espacio_miss) & (df[var].isna())

                df.loc[idx_missings, var] = df.loc[df[espacio] == mejor_espacio, var].values[:idx_missings.sum()] * mejor_multiplicador

    
    df_matches = pd.DataFrame(registros)
    
    return df, df_matches






import pandas as pd
import numpy as np

def introducir_nans(df, tiempo, espacio, formato_fecha, freq_meses):
    """
    Introduce NaNs en el dataset para asegurar que todas las combinaciones de tiempo y espacio estén presentes.

    Parámetros:
    df           -> DataFrame original.
    tiempo       -> Nombre de la columna temporal.
    espacio      -> Nombre de la columna espacial.
    formato_fecha -> Formato de la fecha en la columna de tiempo (ej. "%Y-%m-%d").
    freq_meses   -> Número de meses entre observaciones consecutivas.

    Retorna:
    DataFrame con las combinaciones tiempo-espacio completas e imputaciones NaN donde sea necesario.
    """
    df = df.copy()

    df[tiempo] = pd.to_datetime(df[tiempo], format=formato_fecha, errors='coerce')

    min_fecha = df[tiempo].min()
    max_fecha = df[tiempo].max()
    fechas_completas = pd.date_range(start=min_fecha, end=max_fecha, freq=f'{freq_meses}MS')

    espacios_unicos = df[espacio].unique()

    combinaciones = pd.MultiIndex.from_product([fechas_completas, espacios_unicos], names=[tiempo, espacio])
    df_completo = pd.DataFrame(index=combinaciones).reset_index()

    df_final = df_completo.merge(df, on=[tiempo, espacio], how="left")

    return df_final






def completar_fechas(df, variables, var_temporal, var_grupo, fecha_inicio, fecha_fin):
    """
    Completa el dataset con valores faltantes en un rango de fechas dado,
    utilizando el valor observado más cercano dentro de cada grupo.
    
    :param df: DataFrame con los datos.
    :param variables: Lista de variables a completar.
    :param var_temporal: Nombre de la variable temporal.
    :param var_grupo: Nombre de la variable espacial (ej. Municipio, Provincia).
    :param fecha_inicio: Límite inferior de fecha (datetime).
    :param fecha_fin: Límite superior de fecha (datetime).
    :return: DataFrame con las fechas completadas.
    """
    df = df.copy()
    df[var_temporal] = pd.to_datetime(df[var_temporal])
    
    fechas = pd.date_range(start=fecha_inicio, end=fecha_fin, freq='MS')  
    grupos = df[var_grupo].unique()
    df_completo = pd.MultiIndex.from_product([grupos, fechas], names=[var_grupo, var_temporal]).to_frame(index=False)
    
    df = pd.merge(df_completo, df, on=[var_grupo, var_temporal], how='left')
    
    for variable in variables:
        df[variable] = df.groupby(var_grupo)[variable].apply(lambda group: group.fillna(method='ffill').fillna(method='bfill'))
    
    return df







import pandas as pd

def aplicar_imputacion_similitud_full(df, variables, espacio, tiempo, fecha_inicio, fecha_fin):
    """
    Filtra el dataset para quedarse solo con las fechas donde todos los municipios tienen datos completos,
    luego aplica imputación espacial y finalmente completa las fechas faltantes.
    
    :param df: DataFrame con los datos.
    :param variables: Lista de variables a imputar.
    :param espacio: Columna que representa la unidad espacial (ej. 'Municipio', 'Provincia').
    :param tiempo: Columna que representa el tiempo (ej. 'Código mes', 'Año').
    :param fecha_inicio: Fecha de inicio para completar las fechas (datetime).
    :param fecha_fin: Fecha de fin para completar las fechas (datetime).
    :return: DataFrame imputado y completado.
    """
    df = df.copy()
    
    if not np.issubdtype(df[tiempo].dtype, np.datetime64):
        df[tiempo] = pd.to_datetime(df[tiempo], errors='coerce')
    
    fechas_validas = df.groupby(tiempo).apply(lambda x: x[variables].notna().all(axis=1).all()).index
    df_validado = df[df[tiempo].isin(fechas_validas)]
    
    df_imputado, _ = imputar_espacialmente_por_similitud(df_validado, variables, espacio, tiempo)
    
    df_completado = completar_fechas(df_imputado, variables, tiempo, espacio, fecha_inicio, fecha_fin)
    
    return df_completado






def expandir_anual_a_mensual(df, variables, var_temporal, var_grupo, es_media=True, desfasar_1_ano=False):
    """
    Convierte un dataset con datos anuales a formato mensual.

    :param df: DataFrame con los datos anuales.
    :param variables: Lista de variables a expandir.
    :param var_temporal: Nombre de la variable temporal (ej. Año).
    :param var_grupo: Nombre de la variable espacial (ej. Municipio, Provincia).
    :param es_media: Si True, repite el valor anual en todos los meses; si False, divide entre 12.
    :param desfasar_1_ano: Si True, los datos se asignan al año siguiente (útil para inputs anuales conocidos al final del año).
    :return: DataFrame en formato mensual (y opcionalmente desfasado).
    """
    df = df.copy()
    df[var_temporal] = pd.to_datetime(df[var_temporal].astype(str) + '-01-01')

    df_expandidos = []
    for _, row in df.iterrows():
        anio = row[var_temporal].year
        if desfasar_1_ano:
            anio += 1  
        meses = pd.date_range(start=f"{anio}-01-01", end=f"{anio}-12-01", freq='MS')
        for mes in meses:
            nueva_fila = row.copy()
            nueva_fila[var_temporal] = mes
            for variable in variables:
                nueva_fila[variable] = row[variable] if es_media else row[variable] / 12
            df_expandidos.append(nueva_fila)

    return pd.DataFrame(df_expandidos)







import pandas as pd
import numpy as np

def asignar_grupo_edad(edad):
    edad = edad.split()[0]  
    
    if edad == '15': 
        return '15 y más años'
    elif edad == '90': 
        return '55 y más años'
    
    edad = int(edad)
    
    if 15 <= edad <= 19:
        return 'De 15 a 19 años'
    elif 20 <= edad <= 24:
        return 'De 20 a 24 años'
    elif 25 <= edad <= 29:
        return 'De 25 a 29 años'
    elif 30 <= edad <= 34:
        return 'De 30 a 34 años'
    elif 35 <= edad <= 39:
        return 'De 35 a 39 años'
    elif 40 <= edad <= 44:
        return 'De 40 a 44 años'
    elif 45 <= edad <= 49:
        return 'De 45 a 49 años'
    elif 50 <= edad <= 54:
        return 'De 50 a 54 años'
    else:
        return '55 y más años'



import pandas as pd

def ajustar_inflacion_por_provincia(
    df,
    df_ipc,
    variables_monetarias,
    columna_fecha_df,
    columna_provincia_df,
    columna_fecha_ipc='Periodo',
    columna_provincia_ipc='Provincia código'
):
    """
    Ajusta variables monetarias por inflación usando el IPC específico de cada provincia.
    Versión final: corrige el error de tipos de datos (int vs object) en la unión.
    """
    df_ajustado = df.copy()
    df_ipc_copy = df_ipc.copy()


    try:
        df_ajustado[columna_provincia_df] = df_ajustado[columna_provincia_df].astype(str).str.zfill(2)
        df_ipc_copy[columna_provincia_ipc] = df_ipc_copy[columna_provincia_ipc].astype(str).str.zfill(2)
    except Exception as e:
        print(f"Error al estandarizar los códigos de provincia. Verifica que los nombres '{columna_provincia_df}' y '{columna_provincia_ipc}' son correctos.")
        print(f"Error original: {e}")
        return None


    try:
        df_ajustado[columna_fecha_df] = pd.to_datetime(df_ajustado[columna_fecha_df])
        df_ipc_copy[columna_fecha_ipc] = pd.to_datetime(df_ipc_copy[columna_fecha_ipc])
        df_ajustado['Fecha_Merge'] = df_ajustado[columna_fecha_df].dt.to_period('M').dt.to_timestamp()
    except Exception as e:
        print(f"Error al procesar las columnas de fecha. Verifica que los nombres '{columna_fecha_df}' y '{columna_fecha_ipc}' son correctos y su formato es convertible a fecha.")
        print(f"Error original: {e}")
        return None


    ipc_base_por_provincia = df_ipc_copy.sort_values(columna_fecha_ipc).groupby(columna_provincia_ipc).last()
    ipc_base_por_provincia = ipc_base_por_provincia.rename(columns={'IPC': 'IPC_Base'})[['IPC_Base']]

    df_ajustado = pd.merge(
        df_ajustado,
        df_ipc_copy, 
        left_on=['Fecha_Merge', columna_provincia_df],
        right_on=[columna_fecha_ipc, columna_provincia_ipc],
        how='left'
    )

    df_ajustado = pd.merge(
        df_ajustado,
        ipc_base_por_provincia,
        left_on=columna_provincia_df,
        right_index=True,
        how='left'
    )


    if df_ajustado['IPC'].isnull().any():
        num_nulos = df_ajustado['IPC'].isnull().sum()
        print(f"Advertencia: {num_nulos} filas no encontraron un IPC correspondiente. No se ajustarán.")

    valid_ipc = df_ajustado['IPC'].notna() & (df_ajustado['IPC'] != 0)
    for var in variables_monetarias:
        df_ajustado.loc[valid_ipc, var] = (df_ajustado.loc[valid_ipc, var] / df_ajustado.loc[valid_ipc, 'IPC']) * df_ajustado.loc[valid_ipc, 'IPC_Base']

    columnas_a_eliminar = ['Fecha_Merge', 'IPC', 'IPC_Base', 'Provincia nombre', columna_fecha_ipc, columna_provincia_ipc]
    df_ajustado.drop(columns=[col for col in columnas_a_eliminar if col in df_ajustado.columns], inplace=True, errors='ignore')

    return df_ajustado

import pandas as pd
import numpy as np

def compute_error_matrix(
    df: pd.DataFrame,
    col_muni: str,
    col_date: str,
    col_actual: str,
    col_pred: str,
    metric: str = "mape",  # "mape" | "z_resid" | "std_abs"
    date_sort="auto"       # "auto" | "asc" | "desc"
) -> pd.DataFrame:
    data = df.copy()
    data[col_date] = pd.to_datetime(data[col_date])

    resid = data[col_actual] - data[col_pred]
    abs_resid = resid.abs()

    if metric.lower() == "mape":
        denom = data[col_actual].replace(0, np.nan).abs()
        metric_values = (abs_resid / denom)
    elif metric.lower() == "z_resid":
        data['__resid__'] = resid.values
        mu = data.groupby(col_muni)['__resid__'].transform('mean')
        sd = data.groupby(col_muni)['__resid__'].transform('std').replace(0, np.nan)
        metric_values = (data['__resid__'] - mu) / sd
        data.drop(columns=['__resid__'], inplace=True)
    elif metric.lower() == "std_abs":
        sd_y = data.groupby(col_muni)[col_actual].transform('std').replace(0, np.nan)
        metric_values = abs_resid / sd_y
    else:
        raise ValueError("metric must be one of: 'mape', 'z_resid', 'std_abs'")

    data['__metric__'] = metric_values
    mat = data.pivot_table(index=col_date, columns=col_muni, values='__metric__', aggfunc='mean')

    if date_sort == "asc" or (date_sort == "auto"):
        mat = mat.sort_index(ascending=True)
    elif date_sort == "desc":
        mat = mat.sort_index(ascending=False)

    return mat


def export_matrices_to_excel(
    matrices: dict,                  # {"NombreHoja": dataframe_matrix, ...}
    outfile: str,
    as_percent_sheets: set = None,   # set con nombres de hoja que quieres en %
    cmap_colors=("white", "#FFE9A8", "#FF6F69"),
    global_vmin: float = None,       # mínimo global deseado (numérico)
    global_vmax: float = None,       # máximo global deseado (numérico)
    clip_low_to_black: bool = False  # si True, también pinta negro lo < vmin
):
    """
    Exporta múltiples matrices a distintas hojas de un mismo Excel con:
      - Escala de colores común (min/max fijos).
      - Valores > max (y opcionalmente < min) con relleno negro.
    """
    as_percent_sheets = as_percent_sheets or set()


    if global_vmin is None or global_vmax is None:
        all_vals = []
        for mat in matrices.values():
            vals = mat.values.ravel()
            vals = vals[~np.isnan(vals)]
            vals = vals[np.isfinite(vals)]
            all_vals.append(vals)
        if len(all_vals) == 0 or sum(len(v) for v in all_vals) == 0:
            raise ValueError("No hay valores válidos para establecer el rango global.")
        all_vals = np.concatenate(all_vals)
        
        if global_vmin is None:
            global_vmin = float(np.nanpercentile(all_vals, 1))
        if global_vmax is None:
            global_vmax = float(np.nanpercentile(all_vals, 99))


    if not np.isfinite(global_vmin) or not np.isfinite(global_vmax):
        raise ValueError("global_vmin/global_vmax deben ser finitos.")
    if global_vmin >= global_vmax:
        
        eps = 1e-9 if global_vmin == 0 else abs(global_vmin) * 1e-6
        global_vmin, global_vmax = global_vmin - eps, global_vmax + eps

    with pd.ExcelWriter(outfile, engine="xlsxwriter", datetime_format='yyyy-mm-dd') as writer:
        wb = writer.book
        black_fill = wb.add_format({'bg_color': '#000000', 'font_color': '#FFFFFF'})

        for sheet_name, mat in matrices.items():
            mat_to_export = mat.copy()
            as_percent = sheet_name in as_percent_sheets


            if as_percent:
                mat_to_export = mat_to_export * 100.0
                vmin = global_vmin * 100.0
                vmax = global_vmax * 100.0
                mid  = (vmin + vmax) / 2.0
            else:
                vmin, vmax = global_vmin, global_vmax
                mid  = (vmin + vmax) / 2.0

            safe_sheet_name = sheet_name[:31]
            mat_to_export.to_excel(writer, sheet_name=safe_sheet_name)

            ws = writer.sheets[safe_sheet_name]
            nrows, ncols = mat_to_export.shape
            first_row, first_col = 1, 1
            last_row, last_col = nrows, ncols


            ws.conditional_format(first_row, first_col, last_row, last_col, {
                'type': '3_color_scale',
                'min_type': 'num', 'min_value': vmin,
                'mid_type': 'num', 'mid_value': mid,
                'max_type': 'num', 'max_value': vmax,
                'min_color': cmap_colors[0],
                'mid_color': cmap_colors[1],
                'max_color': cmap_colors[2],
            })


            ws.conditional_format(first_row, first_col, last_row, last_col, {
                'type': 'cell',
                'criteria': '>',
                'value': vmax,
                'format': black_fill
            })


            if clip_low_to_black:
                ws.conditional_format(first_row, first_col, last_row, last_col, {
                    'type': 'cell',
                    'criteria': '<',
                    'value': vmin,
                    'format': black_fill
                })


            if as_percent:
                pct_fmt = wb.add_format({'num_format': '0.0%"'})
                ws.set_column(first_col, last_col, 12, pct_fmt)
            else:
                ws.set_column(first_col, last_col, 12)

            ws.freeze_panes(1, 1)


def build_and_export_multi(
    df: pd.DataFrame,
    col_muni: str,
    col_date: str,
    col_actual: str,
    col_preds: list,
    sheet_names: list,
    metric: str = "mape",
    outfile: str = "errores_heatmap_multi.xlsx",
    global_vmin: float = None,
    global_vmax: float = None,
    clip_low_to_black: bool = False
):
    """
    Calcula matrices por cada columna de predicción y las exporta a un único Excel
    con una escala de colores común [global_vmin, global_vmax]. Los valores fuera
    del rango se pintan en negro (por arriba; por abajo si clip_low_to_black=True).
    """
    if len(col_preds) != len(sheet_names):
        raise ValueError("col_preds y sheet_names deben tener la misma longitud.")

    matrices = {}
    for pred_col, sheet in zip(col_preds, sheet_names):
        mat = compute_error_matrix(
            df=df,
            col_muni=col_muni,
            col_date=col_date,
            col_actual=col_actual,
            col_pred=pred_col,
            metric=metric,
            date_sort="auto"
        )
        matrices[sheet] = mat

    as_percent_sheets = set(sheet_names) if metric.lower() == "mape" else set()

    export_matrices_to_excel(
        matrices=matrices,
        outfile=outfile,
        as_percent_sheets=as_percent_sheets,
        global_vmin=global_vmin,
        global_vmax=global_vmax,
        clip_low_to_black=clip_low_to_black
    )

    return matrices
