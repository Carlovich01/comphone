"""
Chart Generator using Matplotlib and Pandas

Generates charts for:
1. Price history (line chart)
2. Specification distribution (bar chart)
3. Phone comparison charts (side-by-side comparisons)
4. Price comparison between variants
"""
import matplotlib
matplotlib.use('Agg')  # Non-interactive backend
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import pandas as pd
import numpy as np
from datetime import datetime
from typing import List, Dict, Tuple, Any, Optional
import io
import base64
from collections import Counter

# Configure matplotlib for better-looking charts
plt.style.use('seaborn-v0_8-darkgrid')


class ChartGenerator:
    """Generator for matplotlib charts"""

    COLORS = {
        "Fravega": "#dc004e",
        "Cetrogar": "#0e7db0ff",
        "primary": "#0e7db0ff",
        "secondary": "#dc004e",
    }

    # Color palette for different stores/substores
    COLOR_PALETTE = [
        "#dc004e",  # Fravega red
        "#0e7db0ff",  # Cetrogar blue
        "#FF6B35",  # Orange
        "#004E89",  # Dark blue
        "#F77F00",  # Dark orange
        "#06A77D",  # Teal
        "#9D4EDD",  # Purple
        "#E63946",  # Red
        "#2A9D8F",  # Green-blue
        "#E9C46A",  # Yellow
        "#F4A261",  # Light orange
        "#264653",  # Dark teal
        "#E07A5F",  # Salmon
        "#81B29A",  # Sage green
        "#F2CC8F",  # Beige
    ]

    @staticmethod
    def generate_price_history_chart(
        historico: List[Dict],
        title: str = "Historial de Precios",
        width: int = 12,
        height: int = 6
    ) -> str:
        """
        Generate price history line chart

        Args:
            historico: List of dicts with 'fecha', 'precio', 'tienda'
            title: Chart title
            width: Figure width in inches
            height: Figure height in inches

        Returns:
            Base64-encoded PNG image string
        """
        if not historico:
            return ChartGenerator._generate_empty_chart("No hay datos de precios disponibles")

        # Group by store
        stores = {}
        for entry in historico:
            tienda = entry["tienda"]
            if tienda not in stores:
                stores[tienda] = {"fechas": [], "precios": []}

            stores[tienda]["fechas"].append(entry["fecha"])
            stores[tienda]["precios"].append(entry["precio"])

        # Create figure
        fig, ax = plt.subplots(figsize=(width, height))

        # Get unique stores and assign colors
        store_names = list(stores.keys())
        
        # Plot each store with a unique color
        for idx, (tienda, data) in enumerate(stores.items()):
            # Use color from palette, cycling if needed
            color = ChartGenerator.COLOR_PALETTE[idx % len(ChartGenerator.COLOR_PALETTE)]
            
            ax.plot(
                data["fechas"],
                data["precios"],
                marker='o',
                label=tienda,
                color=color,
                linewidth=2,
                markersize=6
            )

        # Format x-axis dates in day/month/year format
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%d/%m/%Y'))
        ax.xaxis.set_major_locator(mdates.DayLocator(interval=1))  # Show every 1 days
        fig.autofmt_xdate(rotation=45, ha='right')

        # Labels and title
        ax.set_xlabel('Fecha', fontsize=12, fontweight='bold')
        ax.set_ylabel('Precio (ARS)', fontsize=12, fontweight='bold')
        ax.set_title(title, fontsize=14, fontweight='bold', pad=20)

        # Grid
        ax.grid(True, alpha=1, linewidth=2)

        # Legend
        ax.legend(loc='best', fontsize=10)

        # Format y-axis for currency
        ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f'${x:,.0f}'))

        # Tight layout
        plt.tight_layout()

        # Convert to base64
        return ChartGenerator._fig_to_base64(fig)

    @staticmethod
    def generate_price_history_by_product_chart(
        historico: List[Dict],
        title: str = "Historial de Precio",
        width: int = 10,
        height: int = 5
    ) -> str:
        """
        Generate individual price history chart for a single product

        Args:
            historico: List of dicts with 'fecha', 'precio' for one product
            title: Chart title (should include product name)
            width: Figure width in inches
            height: Figure height in inches

        Returns:
            Base64-encoded PNG image string
        """
        if not historico:
            return ChartGenerator._generate_empty_chart("No hay datos de precios disponibles")

        # Sort by date to ensure correct line connections
        historico_ordenado = sorted(historico, key=lambda x: x["fecha"])

        # Extract data
        fechas = [entry["fecha"] for entry in historico_ordenado]
        precios = [entry["precio"] for entry in historico_ordenado]

        # Create figure
        fig, ax = plt.subplots(figsize=(width, height))

        # Plot line connecting all points
        ax.plot(
            fechas,
            precios,
            marker='o',
            linestyle='-',  # Solid line connecting points
            color=ChartGenerator.COLORS["primary"],
            linewidth=2.5,
            markersize=8,
            markerfacecolor=ChartGenerator.COLORS["primary"],
            markeredgecolor='white',
            markeredgewidth=3
        )

        # Format x-axis dates
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%d/%m/%Y'))
        
        # Get unique dates to avoid repetition in axis labels
        unique_dates = sorted(set(fechas))
        
        # If we have few dates (<=7), show them all
        if len(unique_dates) <= 7:
            ax.set_xticks(unique_dates)
        else:
            # For more dates, let matplotlib auto-locate
            ax.xaxis.set_major_locator(mdates.AutoDateLocator())
        
        fig.autofmt_xdate(rotation=45, ha='right')

        # Labels and title
        ax.set_xlabel('Fecha', fontsize=11, fontweight='bold')
        ax.set_ylabel('Precio (ARS)', fontsize=11, fontweight='bold')
        ax.set_title(title, fontsize=12, fontweight='bold', pad=15)

        # Grid - Mejorada con líneas más visibles y en ambos ejes
        ax.grid(True, which='major', axis='both', alpha=0.6, linewidth=1.2, linestyle='-', color='gray')
        ax.grid(True, which='minor', axis='both', alpha=0.3, linewidth=0.6, linestyle=':', color='gray')
        ax.minorticks_on()

        # Format y-axis for currency
        ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f'${x:,.0f}'))

        # Tight layout
        plt.tight_layout()

        # Convert to base64
        return ChartGenerator._fig_to_base64(fig)

    @staticmethod
    def generate_spec_distribution_chart(
        spec_name: str,
        data: Any,
        width: int = 10,
        height: int = 6,
        is_numeric: bool = True,
        datos_nulos: int = 0
    ) -> str:
        """
        Generate specification distribution chart (histogram for numeric, bar chart for categorical)

        Args:
            spec_name: Name of the specification (e.g., "RAM", "Almacenamiento")
            data: For numeric: List of raw numeric values [10, 20, 30, ...]
                  For categorical: List of tuples [(value, count), ...]
            width: Figure width in inches
            height: Figure height in inches
            is_numeric: True for numeric variables (uses histogram), False for categorical (uses bar chart)
            datos_nulos: Number of null values in the dataset

        Returns:
            Base64-encoded PNG image string
        """
        if not data:
            return ChartGenerator._generate_empty_chart(f"No hay datos de {spec_name} disponibles")

        # Check if data appears to be timestamps (for date fields)
        is_timestamp = False
        if is_numeric and data:
            # Check if values look like timestamps (year 2000-2030 in seconds since epoch)
            sample_val = data[0]
            if 946684800 <= sample_val <= 1893456000:  # Jan 1 2000 to Jan 1 2030
                is_timestamp = True

        # Create figure
        fig, ax = plt.subplots(figsize=(width, height))

        if is_numeric:
            # For numeric variables: use histogram with automatic binning
            n, bins, patches = ax.hist(
                data,
                bins='auto',
                color=ChartGenerator.COLORS["primary"],
                alpha=0.8,
                edgecolor='black',
                linewidth=2
            )

            # Calculate statistics using pandas
            data_series = pd.Series(data)
            media = data_series.mean()
            mediana = data_series.median()

            # Calculate mode (most frequent value in data)
            mode_result = data_series.mode()
            if not mode_result.empty:
                moda = mode_result[0]  # Use first mode if multiple exist
            else:
                moda = mediana  # Fallback to median if no mode exists

            # Calculate sample size
            tamanio_muestra = len(data)

            # Draw vertical lines for mean, median, and mode
            y_max = ax.get_ylim()[1]

            if is_timestamp:
                # For timestamps, show dates in legend
                media_date = datetime.fromtimestamp(media).strftime('%d/%m/%Y')
                mediana_date = datetime.fromtimestamp(mediana).strftime('%d/%m/%Y')
                moda_date = datetime.fromtimestamp(moda).strftime('%d/%m/%Y')

                ax.axvline(media, color='#e74c3c', linestyle='--', linewidth=2.5,
                          label=f'Media: {media_date}', zorder=4)
                ax.axvline(mediana, color='#9b59b6', linestyle='--', linewidth=2.5,
                          label=f'Mediana: {mediana_date}', zorder=4)
                ax.axvline(moda, color='#f39c12', linestyle='--', linewidth=2.5,
                          label=f'Moda: {moda_date}', zorder=4)
            else:
                ax.axvline(media, color='#e74c3c', linestyle='--', linewidth=2.5,
                          label=f'Media: {media:.2f}', zorder=4)
                ax.axvline(mediana, color='#9b59b6', linestyle='--', linewidth=2.5,
                          label=f'Mediana: {mediana:.2f}', zorder=4)
                ax.axvline(moda, color='#f39c12', linestyle='--', linewidth=2.5,
                          label=f'Moda: {moda:.2f}', zorder=4)

            # Add text box with sample info (outside plot area, top right)
            textstr = f'n = {tamanio_muestra}\nNulos = {datos_nulos}'
            props = dict(boxstyle='round', facecolor='wheat', alpha=0.9, edgecolor='black', linewidth=1.5)
            ax.text(1.02, 1.0, textstr, transform=ax.transAxes, fontsize=10,
                   verticalalignment='top', bbox=props)

            # Format x-axis for timestamps
            if is_timestamp:
                # Convert tick positions to dates
                def timestamp_formatter(x, pos):
                    try:
                        return datetime.fromtimestamp(x).strftime('%m/%Y')
                    except (ValueError, OSError):
                        return ''
                
                ax.xaxis.set_major_formatter(plt.FuncFormatter(timestamp_formatter))
                # Rotate labels for better readability
                plt.setp(ax.xaxis.get_majorticklabels(), rotation=45, ha='right')
        else:
            # For categorical variables: use bar chart
            # Sort data by value
            data_sorted = sorted(data, key=lambda x: x[0])
            labels = [str(x[0]) for x in data_sorted]
            values = [x[1] for x in data_sorted]

            # Calculate sample size for categorical
            tamanio_muestra = sum(values)

            # Create bars
            bars = ax.bar(
                labels,
                values,
                color=ChartGenerator.COLORS["primary"],
                alpha=0.8,
                edgecolor='black',
                linewidth=2
            )

            # Add value labels on top of bars
            for bar in bars:
                height_val = bar.get_height()
                ax.text(
                    bar.get_x() + bar.get_width() / 2.,
                    height_val,
                    f'{int(height_val)}',
                    ha='center',
                    va='bottom',
                    fontsize=10,
                    fontweight='bold'
                )

            # Add text box with sample info (outside plot area, top right)
            textstr = f'n = {tamanio_muestra}\nNulos = {datos_nulos}'
            props = dict(boxstyle='round', facecolor='wheat', alpha=0.9, edgecolor='black', linewidth=1.5)
            ax.text(1.02, 1.0, textstr, transform=ax.transAxes, fontsize=10,
                   verticalalignment='top', bbox=props)

        # Labels and title
        ax.set_xlabel(spec_name, fontsize=12, fontweight='bold')
        ax.set_ylabel('Cantidad de celulares', fontsize=12, fontweight='bold')
        ax.set_title(
            f'Distribución de {spec_name} en celulares',
            fontsize=14,
            fontweight='bold',
            pad=20
        )

        # Add legend for numeric charts
        if is_numeric:
            ax.legend(loc='upper right', fontsize=9, framealpha=0.9)

        # Grid
        ax.grid(True, axis='y', alpha=1, linewidth=2)

        # Tight layout
        plt.tight_layout()

        # Convert to base64
        return ChartGenerator._fig_to_base64(fig)

    @staticmethod
    def generate_comparison_chart(
        field_name: str,
        data: Any,
        current_value: Any,
        variant_name: str,
        width: int = 12,
        height: int = 7,
        is_numeric: bool = True,
        datos_nulos: int = 0,
        current_value_2: Any = None,
        variant_name_2: str = None
    ) -> str:
        """
        Generate comparison chart showing how one or two variants compare to all others

        Args:
            field_name: Name of the field being compared
            data: For numeric: List of raw numeric values [10, 20, 30, ...]
                  For categorical: List of tuples [(value, count), ...]
            current_value: Value for the first variant
            variant_name: Name of the first variant
            width: Figure width in inches
            height: Figure height in inches
            is_numeric: True for numeric variables (uses histogram), False for categorical (uses bar chart)
            datos_nulos: Number of null values in the dataset
            current_value_2: Value for the second variant (optional, for dual comparison)
            variant_name_2: Name of the second variant (optional, for dual comparison)

        Returns:
            Base64-encoded PNG image string
        """
        if not data:
            return ChartGenerator._generate_empty_chart(f"No hay datos de {field_name} disponibles")

        # Check if data appears to be timestamps (for date fields)
        is_timestamp = False
        if is_numeric and data:
            # Check if values look like timestamps (year 2000-2030 in seconds since epoch)
            sample_val = data[0]
            if 946684800 <= sample_val <= 1893456000:  # Jan 1 2000 to Jan 1 2030
                is_timestamp = True

        # Create figure
        fig, ax = plt.subplots(figsize=(width, height))

        if is_numeric:
            # For numeric variables: use histogram with automatic binning
            n, bins, patches = ax.hist(
                data,
                bins='auto',
                color=ChartGenerator.COLORS["primary"],
                alpha=0.6,
                edgecolor='black',
                linewidth=1.2
            )

            # Calculate statistics using pandas
            # Convert to float to handle Decimal types from database
            data_float = [float(x) for x in data]
            data_series = pd.Series(data_float)
            media = data_series.mean()
            mediana = data_series.median()
            desviacion_std = data_series.std()  # Desviación estándar
            
            # Calculate coefficient of variation (CV = std/mean * 100)
            coeficiente_variacion = (desviacion_std / media * 100) if media != 0 else 0

            # Calculate mode (most frequent value in data)
            mode_result = data_series.mode()
            if not mode_result.empty:
                moda = mode_result[0]  # Use first mode if multiple exist
            else:
                moda = mediana  # Fallback to median if no mode exists

            # Calculate sample size
            tamanio_muestra = len(data)
            
            # Draw vertical lines for mean, median, and mode
            if is_timestamp:
                # For timestamps, show dates in legend
                media_date = datetime.fromtimestamp(media).strftime('%d/%m/%Y')
                mediana_date = datetime.fromtimestamp(mediana).strftime('%d/%m/%Y')
                moda_date = datetime.fromtimestamp(moda).strftime('%d/%m/%Y')

                ax.axvline(media, color="#000000", linestyle='--', linewidth=2.5,
                          label=f'Media: {media_date}', zorder=4)
                ax.axvline(mediana, color='#9b59b6', linestyle='--', linewidth=2.5,
                          label=f'Mediana: {mediana_date}', zorder=4)
                ax.axvline(moda, color='#f39c12', linestyle='--', linewidth=2.5,
                          label=f'Moda: {moda_date}', zorder=4)

                # Check for tie in timestamp values
                has_tie = (current_value is not None and current_value_2 is not None and 
                          current_value == current_value_2)

                # Add vertical line(s) to show where variant(s) are
                if has_tie:
                    # Both variants have the same value (tie)
                    current_date = datetime.fromtimestamp(current_value).strftime('%d/%m/%Y')
                    ax.axvline(
                        current_value,
                        color="#2FFF00",  # Purple for tie
                        linestyle='-',
                        linewidth=3.5,
                        label=f'Empate {current_date}',
                        zorder=6
                    )
                else:
                    # Different values
                    if current_value is not None:
                        current_date = datetime.fromtimestamp(current_value).strftime('%d/%m/%Y')
                        label_text = variant_name if variant_name_2 else 'Este celular'
                        ax.axvline(
                            current_value,
                            color=ChartGenerator.COLORS["secondary"],
                            linestyle='-',
                            linewidth=3,
                            label=f'{label_text}: {current_date}',
                            zorder=6
                        )
                    
                    if current_value_2 is not None and variant_name_2:
                        current_date_2 = datetime.fromtimestamp(current_value_2).strftime('%d/%m/%Y')
                        ax.axvline(
                            current_value_2,
                            color='#FF6B35',  # Orange color for second variant
                            linestyle='-',
                            linewidth=3,
                            label=f'{variant_name_2}: {current_date_2}',
                            zorder=6
                        )
            else:
                ax.axvline(media, color="#000000", linestyle='--', linewidth=2.5,
                          label=f'Media: {media:.2f}', zorder=4)
                ax.axvline(mediana, color='#9b59b6', linestyle='--', linewidth=2.5,
                          label=f'Mediana: {mediana:.2f}', zorder=4)
                ax.axvline(moda, color='#f39c12', linestyle='--', linewidth=2.5,
                          label=f'Moda: {moda:.2f}', zorder=4)

                # Check for tie in numeric values (with small tolerance for floating point)
                has_tie = (current_value is not None and current_value_2 is not None and 
                          abs(float(current_value) - float(current_value_2)) < 0.001)

                # Add vertical line(s) to show where variant(s) are
                if has_tie:
                    # Both variants have the same value (tie)
                    ax.axvline(
                        current_value,
                        color='#2FFF00',  # Purple for tie
                        linestyle='-',
                        linewidth=3.5,
                        label=f'Empate: {current_value:.2f}',
                        zorder=6
                    )
                else:
                    # Different values
                    if current_value is not None:
                        label_text = variant_name if variant_name_2 else 'Este celular'
                        ax.axvline(
                            current_value,
                            color=ChartGenerator.COLORS["secondary"],
                            linestyle='-',
                            linewidth=3,
                            label=f'{label_text}: {current_value:.2f}',
                            zorder=6
                        )
                    
                    if current_value_2 is not None and variant_name_2:
                        ax.axvline(
                            current_value_2,
                            color='#FF6B35',  # Orange color for second variant
                            linestyle='-',
                            linewidth=3,
                            label=f'{variant_name_2}: {current_value_2:.2f}',
                            zorder=6
                        )

            # Add text box with sample info and coefficient of variation
            textstr = f'n = {tamanio_muestra}\nNulos = {datos_nulos}\nCoef. Var. = {coeficiente_variacion:.2f}%'
            props = dict(boxstyle='round', facecolor='wheat', alpha=0.9, edgecolor='black', linewidth=1.5)
            ax.text(1.02, 1.0, textstr, transform=ax.transAxes, fontsize=10,
                   verticalalignment='top', bbox=props)

            # Format x-axis for timestamps
            if is_timestamp:
                # Convert tick positions to dates
                def timestamp_formatter(x, pos):
                    try:
                        return datetime.fromtimestamp(x).strftime('%m/%Y')
                    except (ValueError, OSError):
                        return ''
                
                ax.xaxis.set_major_formatter(plt.FuncFormatter(timestamp_formatter))
                # Rotate labels for better readability
                plt.setp(ax.xaxis.get_majorticklabels(), rotation=45, ha='right')

        else:
            # For categorical variables: use bar chart
            # Sort data by value
            import re
            def get_sort_key(value):
                if value is None:
                    return 0
                if isinstance(value, str):
                    # Try to extract first number from range strings
                    match = re.match(r'^(\d+)', value)
                    if match:
                        return int(match.group(1))
                # For numeric values or non-matching strings
                try:
                    return float(value) if value else 0
                except (ValueError, TypeError):
                    return 0

            data_sorted = sorted(data, key=lambda x: get_sort_key(x[0]))

            # Format labels - check if values are dates
            labels = []
            for x in data_sorted:
                value = x[0]
                # Check if it's a datetime object (includes date objects)
                if hasattr(value, 'strftime'):
                    # For dates at start of month (day = 1), show as "Month/Year"
                    if value.day == 1:
                        labels.append(value.strftime('%m/%Y'))
                    else:
                        # Otherwise show full date
                        labels.append(value.strftime('%d/%m/%Y'))
                elif isinstance(value, str):
                    # Skip range strings (like "300k-400k" or "10MP-20MP") - they're not dates
                    if 'k-' in value or 'MP-' in value or ('-' in value and not value.count('-') == 2):
                        labels.append(str(value))
                    else:
                        # Try to parse string as date (from database)
                        try:
                            # Try parsing ISO format with time (yyyy-mm-dd hh:mm:ss)
                            if ' ' in value:
                                date_obj = datetime.strptime(value.split()[0], '%Y-%m-%d')
                            else:
                                # Try parsing ISO format without time (yyyy-mm-dd)
                                date_obj = datetime.strptime(value, '%Y-%m-%d')

                            # Check if it's a month grouping (day = 1)
                            if date_obj.day == 1:
                                labels.append(date_obj.strftime('%m/%Y'))
                            else:
                                labels.append(date_obj.strftime('%d/%m/%Y'))
                        except (ValueError, AttributeError):
                            # Not a date string, keep as is
                            labels.append(str(value))
                else:
                    labels.append(str(value))

            values = [x[1] for x in data_sorted]

            # Calculate sample size for categorical
            tamanio_muestra = sum(values)

            # Create bars with different colors for current variant(s)
            colors = []
            for value, _ in data_sorted:
                # Check for tie (both variants have the same value)
                if current_value_2 is not None and value == current_value and value == current_value_2:
                    colors.append('#2FFF00')  # Purple for tie
                elif value == current_value:
                    colors.append(ChartGenerator.COLORS["secondary"])  # First variant (red)
                elif current_value_2 is not None and value == current_value_2:
                    colors.append('#FF6B35')  # Second variant (orange)
                else:
                    colors.append(ChartGenerator.COLORS["primary"])  # Other values (blue)

            bars = ax.bar(
                labels,
                values,
                color=colors,
                alpha=0.8,
                edgecolor='black',
                linewidth=1.2
            )

            # Add value labels on top of bars
            for i, bar in enumerate(bars):
                height_val = bar.get_height()
                ax.text(
                    bar.get_x() + bar.get_width() / 2.,
                    height_val,
                    f'{int(height_val)}',
                    ha='center',
                    va='bottom',
                    fontsize=10,
                    fontweight='bold'
                )

            # Rotate x labels if many categories
            if len(labels) > 10:
                plt.xticks(rotation=45, ha='right')

            # Add text box with sample info (outside plot area, top right)
            textstr = f'n = {tamanio_muestra}\nNulos = {datos_nulos}'
            props = dict(boxstyle='round', facecolor='wheat', alpha=0.9, edgecolor='black', linewidth=1.5)
            ax.text(1.02, 1.0, textstr, transform=ax.transAxes, fontsize=10,
                   verticalalignment='top', bbox=props)

        # Labels and title
        ax.set_xlabel(field_name, fontsize=12, fontweight='bold')
        ax.set_ylabel('Cantidad de celulares', fontsize=12, fontweight='bold')
        
        # Adjust title based on whether we're comparing one or two variants
        if variant_name_2:
            ax.set_title(
                f'Comparación de {field_name}\n{variant_name} vs {variant_name_2}',
                fontsize=14,
                fontweight='bold',
                pad=20
            )
        else:
            ax.set_title(
                f'{variant_name}\nComparación de {field_name}',
                fontsize=14,
                fontweight='bold',
                pad=20
            )

        # Add legend
        if is_numeric:
            ax.legend(loc='upper right', fontsize=9, framealpha=0.9)
        else:
            from matplotlib.patches import Patch
            if variant_name_2:
                # Check if there's a tie (same value)
                has_tie = current_value is not None and current_value_2 is not None and current_value == current_value_2
                
                if has_tie:
                    # Legend for tie case
                    legend_elements = [
                        Patch(facecolor='#2FFF00', edgecolor='black',
                              label=f'Empate', alpha=0.8),
                        Patch(facecolor=ChartGenerator.COLORS["primary"], edgecolor='black',
                              label='Otros celulares', alpha=0.8)
                    ]
                else:
                    # Legend for dual comparison (no tie)
                    legend_elements = [
                        Patch(facecolor=ChartGenerator.COLORS["secondary"], edgecolor='black',
                              label=variant_name, alpha=0.8),
                        Patch(facecolor='#FF6B35', edgecolor='black',
                              label=variant_name_2, alpha=0.8),
                        Patch(facecolor=ChartGenerator.COLORS["primary"], edgecolor='black',
                              label='Otros celulares', alpha=0.8)
                    ]
            else:
                # Legend for single comparison
                legend_elements = [
                    Patch(facecolor=ChartGenerator.COLORS["secondary"], edgecolor='black',
                          label='Este celular', alpha=0.8),
                    Patch(facecolor=ChartGenerator.COLORS["primary"], edgecolor='black',
                          label='Otros celulares', alpha=0.8)
                ]
            ax.legend(handles=legend_elements, loc='best', fontsize=10)

        # Grid
        ax.grid(True, axis='y', alpha=1, linewidth=2)

        # Tight layout
        plt.tight_layout()

        # Convert to base64
        return ChartGenerator._fig_to_base64(fig)

    @staticmethod
    def _fig_to_base64(fig) -> str:
        """Convert matplotlib figure to base64 string"""
        buffer = io.BytesIO()
        fig.savefig(buffer, format='png', dpi=100, bbox_inches='tight')
        buffer.seek(0)
        image_base64 = base64.b64encode(buffer.read()).decode()
        plt.close(fig)
        return f"data:image/png;base64,{image_base64}"

    @staticmethod
    def _generate_empty_chart(message: str) -> str:
        """Generate an empty chart with a message"""
        fig, ax = plt.subplots(figsize=(8, 4))
        ax.text(
            0.5, 0.5,
            message,
            ha='center',
            va='center',
            fontsize=14,
            transform=ax.transAxes
        )
        ax.axis('off')
        plt.tight_layout()
        return ChartGenerator._fig_to_base64(fig)

    @staticmethod
    def generate_price_comparison_chart(
        variante_1_nombre: str,
        variante_2_nombre: str,
        historico_1: List[Dict],
        historico_2: List[Dict],
        width: int = 14,
        height: int = 7
    ) -> str:
        """
        Generate price comparison chart between two phone variants

        Args:
            variante_1_nombre: Name of first variant
            variante_2_nombre: Name of second variant
            historico_1: Price history for variant 1 (list of dicts with 'fecha', 'precio', 'tienda')
            historico_2: Price history for variant 2
            width: Figure width in inches
            height: Figure height in inches

        Returns:
            Base64-encoded PNG image string
        """
        if not historico_1 and not historico_2:
            return ChartGenerator._generate_empty_chart("No hay datos de precios para comparar")

        # Create DataFrame for variant 1
        df1 = pd.DataFrame(historico_1) if historico_1 else pd.DataFrame()
        if not df1.empty:
            df1['variante'] = variante_1_nombre

        # Create DataFrame for variant 2
        df2 = pd.DataFrame(historico_2) if historico_2 else pd.DataFrame()
        if not df2.empty:
            df2['variante'] = variante_2_nombre

        # Combine dataframes
        if not df1.empty and not df2.empty:
            df = pd.concat([df1, df2], ignore_index=True)
        elif not df1.empty:
            df = df1
        elif not df2.empty:
            df = df2
        else:
            return ChartGenerator._generate_empty_chart("No hay datos de precios para comparar")

        # Create figure with 2 subplots
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(width, height))

        # LEFT PLOT: Price history over time
        for tienda in df['tienda'].unique():
            df_tienda = df[df['tienda'] == tienda]

            for variante in df_tienda['variante'].unique():
                df_var = df_tienda[df_tienda['variante'] == variante]

                color = ChartGenerator.COLORS.get(tienda, ChartGenerator.COLORS["primary"])
                linestyle = '-' if variante == variante_1_nombre else '--'

                ax1.plot(
                    df_var['fecha'],
                    df_var['precio'],
                    marker='o',
                    label=f'{tienda} - {variante}',
                    color=color,
                    linestyle=linestyle,
                    linewidth=2,
                    markersize=5
                )

        ax1.xaxis.set_major_formatter(mdates.DateFormatter('%d/%m/%Y'))
        ax1.xaxis.set_major_locator(mdates.AutoDateLocator())
        fig.autofmt_xdate()

        ax1.set_xlabel('Fecha', fontsize=11, fontweight='bold')
        ax1.set_ylabel('Precio (ARS)', fontsize=11, fontweight='bold')
        ax1.set_title('Evolución de Precios', fontsize=12, fontweight='bold')
        ax1.grid(True, alpha=1, linewidth=2)
        ax1.legend(loc='best', fontsize=8)
        ax1.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f'${x:,.0f}'))

        # RIGHT PLOT: Current price comparison (bar chart)
        # Get latest price for each variant and store
        latest_prices = df.sort_values('fecha').groupby(['variante', 'tienda']).last().reset_index()

        # Create grouped bar chart
        tiendas = latest_prices['tienda'].unique()
        x = np.arange(len(tiendas))
        width_bar = 0.35

        prices_var1 = []
        prices_var2 = []

        for tienda in tiendas:
            p1 = latest_prices[(latest_prices['variante'] == variante_1_nombre) &
                              (latest_prices['tienda'] == tienda)]['precio'].values
            p2 = latest_prices[(latest_prices['variante'] == variante_2_nombre) &
                              (latest_prices['tienda'] == tienda)]['precio'].values

            prices_var1.append(p1[0] if len(p1) > 0 else 0)
            prices_var2.append(p2[0] if len(p2) > 0 else 0)

        bars1 = ax2.bar(x - width_bar/2, prices_var1, width_bar,
                        label=variante_1_nombre, color='#0e7db0ff', alpha=0.8)
        bars2 = ax2.bar(x + width_bar/2, prices_var2, width_bar,
                        label=variante_2_nombre, color='#dc004e', alpha=0.8)

        # Add value labels on bars
        for bars in [bars1, bars2]:
            for bar in bars:
                height = bar.get_height()
                if height > 0:
                    ax2.text(bar.get_x() + bar.get_width()/2., height,
                            f'${height:,.0f}',
                            ha='center', va='bottom', fontsize=9, fontweight='bold')

        ax2.set_xlabel('Tienda', fontsize=11, fontweight='bold')
        ax2.set_ylabel('Precio Actual (ARS)', fontsize=11, fontweight='bold')
        ax2.set_title('Comparación de Precios Actuales', fontsize=12, fontweight='bold')
        ax2.set_xticks(x)
        ax2.set_xticklabels(tiendas)
        ax2.legend(loc='best', fontsize=9)
        ax2.grid(True, axis='y', alpha=1, linewidth=2)

        plt.tight_layout()
        return ChartGenerator._fig_to_base64(fig)

    @staticmethod
    def generate_specs_comparison_chart(
        variante_1_nombre: str,
        variante_2_nombre: str,
        specs_1: Dict[str, Any],
        specs_2: Dict[str, Any],
        width: int = 14,
        height: int = 10
    ) -> str:
        """
        Generate comprehensive specifications comparison chart

        Args:
            variante_1_nombre: Name of first variant
            variante_2_nombre: Name of second variant
            specs_1: Specifications dict for variant 1
            specs_2: Specifications dict for variant 2
            width: Figure width
            height: Figure height

        Returns:
            Base64-encoded PNG image string
        """
        # Define specifications to compare with display names and units
        spec_config = {
            'ram_gb': {'name': 'RAM', 'unit': 'GB', 'type': 'numeric', 'scale': 1},
            'almacenamiento_gb': {'name': 'Almacenamiento', 'unit': 'GB', 'type': 'numeric', 'scale': 1},
            'pantalla_pulgadas': {'name': 'Pantalla', 'unit': 'pulgadas', 'type': 'numeric', 'scale': 1},
            'resolucion': {'name': 'Resolución', 'unit': 'px', 'type': 'resolution', 'scale': 1},
            'tasa_refresco_hz': {'name': 'Tasa Refresco', 'unit': 'Hz', 'type': 'numeric', 'scale': 1},
            'bateria_capacidad_mah': {'name': 'Batería', 'unit': 'mAh', 'type': 'numeric', 'scale': 100},
            'carga_rapida_watts': {'name': 'Carga Rápida', 'unit': 'W', 'type': 'numeric', 'scale': 1},
            'camara_principal': {'name': 'Cámara Principal', 'unit': 'MP', 'type': 'camera', 'scale': 1},
            'camara_frontal': {'name': 'Cámara Frontal', 'unit': 'MP', 'type': 'camera', 'scale': 1},
            'benchmark_antutu': {'name': 'AnTuTu', 'unit': 'x10k', 'type': 'numeric', 'scale': 10000},
        }

        # Prepare data for plotting
        labels = []
        values_1 = []
        values_2 = []
        units = []

        for spec_key, config in spec_config.items():
            val1 = None
            val2 = None

            if config['type'] == 'numeric':
                val1 = specs_1.get(spec_key)
                val2 = specs_2.get(spec_key)
                # Apply scale factor
                scale = config.get('scale', 1)
                if val1 is not None:
                    val1 = val1 / scale
                if val2 is not None:
                    val2 = val2 / scale

            elif config['type'] == 'resolution':
                # Calculate resolution from width x height
                w1, h1 = specs_1.get('resolucion_ancho'), specs_1.get('resolucion_alto')
                w2, h2 = specs_2.get('resolucion_ancho'), specs_2.get('resolucion_alto')

                if w1 and h1:
                    val1 = w1 * h1 / 1000000  # Convert to megapixels
                if w2 and h2:
                    val2 = w2 * h2 / 1000000
                # Apply scale factor
                scale = config.get('scale', 1)
                if val1 is not None:
                    val1 = val1 / scale
                if val2 is not None:
                    val2 = val2 / scale

            elif config['type'] == 'camera':
                # Calculate megapixels from camera resolution
                if 'principal' in spec_key:
                    w1, h1 = specs_1.get('camara_principal_px_ancho'), specs_1.get('camara_principal_px_alto')
                    w2, h2 = specs_2.get('camara_principal_px_ancho'), specs_2.get('camara_principal_px_alto')
                else:
                    w1, h1 = specs_1.get('camara_frontal_px_ancho'), specs_1.get('camara_frontal_px_alto')
                    w2, h2 = specs_2.get('camara_frontal_px_ancho'), specs_2.get('camara_frontal_px_alto')

                if w1 and h1:
                    val1 = (w1 * h1) / 1000000
                if w2 and h2:
                    val2 = (w2 * h2) / 1000000
                # Apply scale factor
                scale = config.get('scale', 1)
                if val1 is not None:
                    val1 = val1 / scale
                if val2 is not None:
                    val2 = val2 / scale

            # Only add if at least one value exists
            if val1 is not None or val2 is not None:
                labels.append(config['name'])
                values_1.append(val1 if val1 is not None else 0)
                values_2.append(val2 if val2 is not None else 0)
                units.append(config['unit'])

        if not labels:
            return ChartGenerator._generate_empty_chart("No hay especificaciones para comparar")

        # Create DataFrame for easier plotting
        df = pd.DataFrame({
            'Especificación': labels,
            variante_1_nombre: values_1,
            variante_2_nombre: values_2,
            'Unidad': units
        })

        # Create figure with subplots
        fig = plt.figure(figsize=(width, height))
        gs = fig.add_gridspec(3, 2, hspace=0.3, wspace=0.3)

        # Plot 1: Horizontal bar chart for all specs
        ax1 = fig.add_subplot(gs[0:2, :])

        y_pos = np.arange(len(labels))
        bar_height = 0.35

        bars1 = ax1.barh(y_pos - bar_height/2, df[variante_1_nombre], bar_height,
                         label=variante_1_nombre, color='#0e7db0ff', alpha=0.8)
        bars2 = ax1.barh(y_pos + bar_height/2, df[variante_2_nombre], bar_height,
                         label=variante_2_nombre, color='#dc004e', alpha=0.8)

        # Add value labels
        for i, (bars, col) in enumerate([(bars1, variante_1_nombre), (bars2, variante_2_nombre)]):
            for j, bar in enumerate(bars):
                width_val = bar.get_width()
                if width_val > 0:
                    label_text = f'{width_val:,.0f} {units[j]}' if units[j] else f'{width_val:,.0f}'
                    ax1.text(width_val, bar.get_y() + bar.get_height()/2.,
                            f'  {label_text}',
                            ha='left', va='center', fontsize=9)

        ax1.set_yticks(y_pos)
        ax1.set_yticklabels(labels)
        ax1.set_xlabel('Valor', fontsize=11, fontweight='bold')
        ax1.set_title('Comparación de Especificaciones', fontsize=13, fontweight='bold', pad=15)
        ax1.legend(loc='best', fontsize=10)
        ax1.grid(True, axis='x', alpha=1, linewidth=2)

        # Plot 2: Network connectivity comparison
        ax2 = fig.add_subplot(gs[2, 0])

        networks = ['2G', '3G', '4G', '5G']
        net_1 = [specs_1.get(f'tiene_{n.lower()}', False) for n in networks]
        net_2 = [specs_2.get(f'tiene_{n.lower()}', False) for n in networks]

        x_net = np.arange(len(networks))
        width_net = 0.35

        ax2.bar(x_net - width_net/2, net_1, width_net,
                label=variante_1_nombre, color='#0e7db0ff', alpha=0.8)
        ax2.bar(x_net + width_net/2, net_2, width_net,
                label=variante_2_nombre, color='#dc004e', alpha=0.8)

        ax2.set_xticks(x_net)
        ax2.set_xticklabels(networks)
        ax2.set_ylabel('Disponible', fontsize=10, fontweight='bold')
        ax2.set_title('Conectividad', fontsize=11, fontweight='bold')
        ax2.set_ylim([0, 1.2])
        ax2.set_yticks([0, 1])
        ax2.set_yticklabels(['No', 'Sí'])
        ax2.legend(loc='best', fontsize=8)
        ax2.grid(True, axis='y', alpha=1, linewidth=2)

        plt.tight_layout()
        return ChartGenerator._fig_to_base64(fig)


# Global instance
chart_generator = ChartGenerator()
