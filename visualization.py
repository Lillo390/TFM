import pandas as pd
import json
import geopandas as gpd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import dash
from dash import dcc, html, Input, Output, State, no_update
import os




try:
    df_path = "./Final data/datos_para_visualizacion_final.csv"
    dict_path = './Final data/diccionario_vars.json'
    
    if not os.path.exists(df_path) or not os.path.exists(dict_path):
        raise FileNotFoundError

    with open(dict_path, 'r', encoding='utf-8') as f:
        diccionario_vars = json.load(f)

    df = pd.read_csv(df_path, sep=',', low_memory=False)
    print("Dataset con predicciones cargado correctamente.")

    df.columns = df.columns.str.strip()

except FileNotFoundError:
    print("Asegúrate de que la carpeta 'Final data' exista y contenga 'datos_para_visualizacion_final.csv' y 'diccionario_vars.json'.")
    exit()
except Exception as e:
    print(f"Ocurrió un error al leer el archivo CSV: {e}")
    exit()

geojson_path = "./georef-spain-municipio.geojson"
if not os.path.exists(geojson_path):
    print(f"¡Error! No se encontró el archivo GeoJSON en la ruta especificada: {geojson_path}")
    exit()
try:
    gdf_municipios = gpd.read_file(geojson_path)
except Exception as e:
    print(f"No se pudo leer el archivo GeoJSON local. Error: {e}")
    exit()

try:
    df['fecha'] = pd.to_datetime(df['Periodo'])
    df['cod_ine'] = df['Código Municipio'].astype(str).str.zfill(5)
    
    unique_dates = sorted(df['fecha'].unique())
    unique_municipios = sorted(df['Municipio'].unique())
    
except KeyError as e:
    print(f"\n--- ¡ERROR DE COLUMNA! ---")
    print(f"No se pudo encontrar la columna {e} en el dataset.")
    exit()



base_variables = [
    {'label': 'Precio m2 Alquiler', 'value': 'Precio m2 Alquiler'},
    {'label': 'Precio m2 Compra', 'value': 'Precio m2 Compra'}
] + [{'label': nombre, 'value': codigo} for codigo, nombre in diccionario_vars.items() if codigo in df.columns]

pred_cols = sorted([col for col in df.columns if col.startswith('prediccion_')])
pred_options = [{'label': col.replace('prediccion_', 'Predicción ').replace('_', ' ').title(), 'value': col} for col in pred_cols]

res_cols = sorted([col for col in df.columns if col.startswith('residuo_')])
res_options = [{'label': col.replace('residuo_', 'Residuo ').replace('_', ' ').title(), 'value': col} for col in res_cols]

all_variables_for_selection = base_variables + pred_options + res_options
municipios_disponibles = [{'label': mun, 'value': mun} for mun in unique_municipios]



app = dash.Dash(__name__, external_stylesheets=['https://codepen.io/chriddyp/pen/bWLwgP.css'])
app.title = "Visualización de Datos y Modelos"
app.config.suppress_callback_exceptions = True


def create_map_layout():
    return html.Div(className='row', children=[
        html.Div(className='seven columns', children=[
            dcc.Graph(id='mapa-coropletico', style={'height': '90vh'})
        ]),
        html.Div(className='five columns', children=[
            html.Label("Selecciona una variable:"),
            dcc.Dropdown(id='variable-selector', options=all_variables_for_selection, value='Precio m2 Alquiler'),
            html.Label("Selecciona un periodo (Mes/Año):", style={'marginTop': '20px'}),
            dcc.Slider(
                id='periodo-slider', min=0, max=len(unique_dates) - 1, value=0,
                marks={i: str(pd.to_datetime(date).year) for i, date in enumerate(unique_dates) if pd.to_datetime(date).month == 1},
                step=1
            ),
            html.Div(id='summary-card', style={'marginTop': '30px', 'padding': '15px', 'border': '1px solid #ddd', 'borderRadius': '5px'}),
            dcc.Graph(id='time-series-chart')
        ])
    ])

def create_comparator_layout():
    return html.Div([
        html.H3("Comparador de Dos Variables por Municipio", style={'textAlign': 'center'}),

        html.Div(className='row', style={'marginTop': '20px'}, children=[
            html.Div(className='four columns', children=[
                html.Label("Selecciona un Municipio:"),
                dcc.Dropdown(id='municipio-dropdown', options=municipios_disponibles, value=municipios_disponibles[0]['value'])
            ]),
            html.Div(className='four columns', children=[
                html.Label("Selecciona Variable 1 (Eje Izquierdo):"),
                dcc.Dropdown(id='var1-dropdown', options=all_variables_for_selection, value='Precio m2 Compra')
            ]),
            html.Div(className='four columns', children=[
                html.Label("Selecciona Variable 2 (Eje Derecho):"),
                dcc.Dropdown(id='var2-dropdown', options=all_variables_for_selection, value='prediccion_rf_compra')
            ])
        ]),

        html.Div(className='row', children=[
            html.Div(className='twelve columns', children=[
                dcc.Checklist(
                    id='same-axis-toggle',
                    options=[{'label': ' Usar un único eje Y para ambas variables', 'value': 'MISMO'}],
                    value=[],
                    style={'fontWeight': 'bold', 'marginTop': '8px'}
                )
            ])
        ]),

        dcc.Graph(id='comparison-chart', style={'height': '50vh', 'marginTop': '20px'}),
        html.Hr(),
        dcc.Checklist(id='global-scatter-toggle', options=[{'label': ' Ver datos globales en el gráfico de dispersión', 'value': 'GLOBAL'}], value=[], style={'fontWeight': 'bold'}),
        dcc.Graph(id='scatter-chart', style={'height': '50vh', 'marginTop': '10px'})
    ])

def create_multi_comparator_layout():
    return html.Div([
        html.H3("Comparador de Múltiples Municipios para una Variable", style={'textAlign': 'center'}),
        html.Div(className='row', style={'marginTop': '20px'}, children=[
            html.Div(className='six columns', children=[
                html.Label("Selecciona una Variable:"),
                dcc.Dropdown(id='multi-var-dropdown', options=all_variables_for_selection, value='Precio m2 Alquiler')
            ]),
            html.Div(className='six columns', children=[
                html.Label("Selecciona Municipios:"),
                dcc.Dropdown(id='multi-mun-dropdown', options=municipios_disponibles, 
                             value=[municipios_disponibles[0]['value']], multi=True)
            ]),
        ]),
        dcc.Graph(id='multi-comparison-chart', style={'height': '70vh', 'marginTop': '20px'})
    ])

app.layout = html.Div([
    dcc.Location(id='url', refresh=False),
    html.H1("Análisis de Datos Socioeconómicos y Modelos", style={'textAlign': 'center'}),
    html.Div([
        dcc.Link('Mapa Interactivo', href='/mapa'),
        html.Span(' | ', style={'padding': '0 10px'}),
        dcc.Link('Comparador de Variables', href='/comparador'),
        html.Span(' | ', style={'padding': '0 10px'}),
        dcc.Link('Comparador Múltiple', href='/comparador-multiple')
    ], style={'textAlign': 'center', 'marginBottom': '20px'}),
    html.Div(id='page-content')
])



@app.callback(Output('page-content', 'children'), [Input('url', 'pathname')])
def display_page(pathname):
    if pathname == '/comparador':
        return create_comparator_layout()
    elif pathname == '/comparador-multiple':
        return create_multi_comparator_layout()
    else:
        return create_map_layout()

@app.callback(
    Output('mapa-coropletico', 'figure'),
    [Input('variable-selector', 'value'), Input('periodo-slider', 'value')]
)
def update_map(variable_seleccionada, periodo_index):
    if periodo_index is None or not variable_seleccionada: return no_update
    selected_date = unique_dates[periodo_index]
    df_filtrado = df[df['fecha'] == selected_date]
    
    nombre_variable = next((item['label'] for item in all_variables_for_selection if item['value'] == variable_seleccionada), variable_seleccionada)

    fig = px.choropleth_mapbox(
        df_filtrado, geojson=gdf_municipios, locations='cod_ine', featureidkey="properties.mun_code",
        color=variable_seleccionada, color_continuous_scale="Viridis", mapbox_style="carto-positron",
        zoom=4.5, center={"lat": 40.416775, "lon": -3.703790}, opacity=0.7,
        labels={variable_seleccionada: nombre_variable}, hover_name="Municipio"
    )
    fig.update_layout(margin={"r":0,"t":40,"l":0,"b":0}, legend_title_text=nombre_variable,
                      title=f"Mostrando datos para: {pd.to_datetime(selected_date).strftime('%B %Y')}")
    return fig

@app.callback(
    [Output('summary-card', 'children'), Output('time-series-chart', 'figure')],
    [Input('mapa-coropletico', 'clickData')],
    [State('variable-selector', 'value')]
)
def display_map_click_data(clickData, variable_seleccionada):
    if clickData is None or not variable_seleccionada:
        return [html.H4("Haz clic en un municipio"), html.P("Selecciona un municipio en el mapa para ver su evolución.")], go.Figure()
    
    municipio_code = clickData['points'][0]['location']
    df_municipio = df[df['cod_ine'] == municipio_code]
    if df_municipio.empty: return no_update, no_update

    nombre_variable = next((item['label'] for item in all_variables_for_selection if item['value'] == variable_seleccionada), variable_seleccionada)
    municipio_nombre = df_municipio['Municipio'].iloc[0]
    summary_card = [html.H4(f"Datos para: {municipio_nombre}"), html.P(f"Variable: {nombre_variable}"), html.P(f"Código INE: {municipio_code}")]
    
    time_series_fig = px.line(df_municipio, x='fecha', y=variable_seleccionada, title=f"Evolución en {municipio_nombre}",
                              labels={'fecha': 'Fecha', variable_seleccionada: 'Valor'})
    time_series_fig.update_traces(mode='lines+markers').update_layout(margin=dict(l=40, r=20, t=40, b=30))
    return summary_card, time_series_fig

@app.callback(
    [Output('comparison-chart', 'figure'),
     Output('scatter-chart', 'figure')],
    [Input('municipio-dropdown', 'value'),
     Input('var1-dropdown', 'value'),
     Input('var2-dropdown', 'value'),
     Input('global-scatter-toggle', 'value'),
     Input('same-axis-toggle', 'value')]
)
def update_comparison_charts(selected_municipality, var1, var2, global_toggle, same_axis_toggle):
    if not all([selected_municipality, var1, var2]):
        return go.Figure(), go.Figure()

    df_municipio = df[df['Municipio'] == selected_municipality]
    nombre_var1 = next((item['label'] for item in all_variables_for_selection if item['value'] == var1), var1)
    nombre_var2 = next((item['label'] for item in all_variables_for_selection if item['value'] == var2), var2)

    same_axis = 'MISMO' in (same_axis_toggle or [])

    line_fig = make_subplots(specs=[[{"secondary_y": True}]])
    line_fig.add_trace(go.Scatter(x=df_municipio['fecha'], y=df_municipio[var1], name=nombre_var1, mode='lines', line=dict(color='blue')), secondary_y=False)
    line_fig.add_trace(go.Scatter(x=df_municipio['fecha'], y=df_municipio[var2], name=nombre_var2, mode='lines', line=dict(color='red')), secondary_y=(not same_axis))

    line_fig.update_layout(title_text=f"Comparativa Temporal en {selected_municipality}", legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))
    line_fig.update_xaxes(title_text="Fecha")

    if same_axis:
        line_fig.update_yaxes(title_text=f"<b>{nombre_var1} & {nombre_var2}</b>", color='black', secondary_y=False)
        line_fig.update_yaxes(secondary_y=True, showticklabels=False, showgrid=False, zeroline=False, title_text=None)
    else:
        line_fig.update_yaxes(title_text=f"<b>{nombre_var1}</b> (Izquierda)", color='blue', secondary_y=False)
        line_fig.update_yaxes(title_text=f"<b>{nombre_var2}</b> (Derecha)", color='red', secondary_y=True)

    is_global = 'GLOBAL' in (global_toggle or [])
    data_for_scatter = df if is_global else df_municipio
    scatter_title = "Correlación Global" if is_global else f"Correlación en {selected_municipality}"

    scatter_fig = px.scatter(
        data_for_scatter,
        x=var1,
        y=var2,
        title=scatter_title,
        labels={var1: nombre_var1, var2: nombre_var2},
        trendline="ols"
    )

    return line_fig, scatter_fig

@app.callback(
    Output('multi-comparison-chart', 'figure'),
    [Input('multi-var-dropdown', 'value'),
     Input('multi-mun-dropdown', 'value')]
)
def update_multi_comparison_chart(selected_variable, selected_municipalities):
    if not selected_variable or not selected_municipalities:
        return go.Figure()

    df_filtered = df[df['Municipio'].isin(selected_municipalities)]
    nombre_variable = next((item['label'] for item in all_variables_for_selection if item['value'] == selected_variable), selected_variable)
    
    fig = px.line(
        df_filtered, x='fecha', y=selected_variable, color='Municipio',
        title=f"Evolución de '{nombre_variable}'",
        labels={'fecha': 'Fecha', selected_variable: 'Valor'}
    )
    fig.update_layout(legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))

    return fig


if __name__ == '__main__':
    app.run(debug=True)
