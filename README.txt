Los principales scripts son:

	- crear_tabla_maestra: Crea la tabla maestra que contiene todos los datos. Esta tabla bebe de los datos contenidos en las carpetas
	del mismo nivel. Dentro de cada una de estas carpetas encontramos un txt con el link a cada una de las tablas utilizadas.
	  
	- Functions: Script con funciones útiles que se utilizan sobre todo en la construcción de la base de datos en 
	crear_tabla_maestra. 

	- Models: Contiene toda la metodología usada para construir los modelos. Este script genera un dataset con las predicciones y los 	residuos de cada modelo para así poder visualizarlo en la app de visualización. 

	- visualization: Este script contiene la aplicación de visualización. Si se tienen dudas de como usar esta aplicación recomiendo 	ir al capítulo 4 del TFM.


Hay otras carpetas que no contienen los datos base, estas son:

	- _pycache_: Se usa para importar las funciones del script Functions.

	- Bibliografía: Recoge artículos usados para la creación de este TFM.

	- Disponibilidad: Esta carpeta recoge las matrices usadas para ver la disponibilidad de los datos.

	- Disponibilidad_imputados: Lo mismo que la carpeta anterior pero después de importar los datos, sirve para asegurar su 	completitud.

	- figuras: Esta carpeta tiene algunas figuras usadas en el TFM.

	- Final data: Tiene varios datasets finales útiles, por ejemplo el que se usa para la aplicación de visualización.

	- GridSearchResults: Tiene los resultados del GridSearch

	- Modelos: Contiene los modelos finales

Nótese que en este reporsitorio se han obviado los archivos grandes por límitación de GitHub. Para descargar el proyecto completo, incluyendo los archivos grandes, usa el siguiente link de Google Drive:

https://drive.google.com/drive/folders/1TtTp6NWjPlYxG23LoujFXR8ncoEt7-aX?usp=sharing

	
