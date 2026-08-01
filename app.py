import streamlit as st
import sqlite3
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import numpy as np
from pathlib import Path

# page setup
st.set_page_config(
    page_title="Fraud Monitoring Dashboard",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded"
)

# some css i found online to make it look better
st.markdown("""
    <style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        margin-bottom: 1rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    </style>
""", unsafe_allow_html=True)

# connect to database
@st.cache_resource
def get_db_connection():
    try:
        conn = sqlite3.connect('./Bank_Fraud_Project.db', check_same_thread=False)
        return conn
    except Exception as e:
        st.error(f"Database connection error: {e}")
        return None

# load customer data
@st.cache_data(ttl=300)
def load_customer_data(_conn):
    query = "SELECT * FROM customers_clean"
    return pd.read_sql_query(query, _conn)

# load transaction data
@st.cache_data(ttl=300)
def load_transaction_data(_conn):
    query = "SELECT * FROM transactions_clean"
    return pd.read_sql_query(query, _conn)

def format_currency(value, country=None, currency=None):
    """format currency based on country"""
    country_currency_map = {
    "USA": "USD", "Canada": "CAD", "UK": "GBP", "Germany": "EUR", "France": "EUR",
    "Australia": "AUD", "India": "INR", "Brazil": "BRL", "Japan": "JPY", "South Korea": "KRW",
    "Mexico": "MXN", "Italy": "EUR", "Spain": "EUR", "Netherlands": "EUR", "Sweden": "SEK",
    "Poland": "PLN", "Switzerland": "CHF", "Russia": "RUB", "China": "CNY", "South Africa": "ZAR",
    "New Zealand": "NZD"
    }

    currency_symbols = {
        "USD": "$", "CAD": "$", "GBP": "£", "EUR": "€",
        "AUD": "$", "INR": "₹", "BRL": "R$", "JPY": "¥",
        "KRW": "₩", "MXN": "$", "SEK": "kr", "PLN": "zł",
        "CHF": "CHF", "RUB": "₽", "CNY": "¥", "ZAR": "R",
        "NZD": "$"
    }

    if currency:
        currency_code = currency
    elif country:
        currency_code = country_currency_map.get(country, "USD")
    else:
        currency_code = "USD"

    symbol = currency_symbols.get(currency_code, currency_code)

    zero_decimal = {"JPY", "KRW"}

    if currency_code in zero_decimal:
        return f"{symbol}{value:,.0f}"
    
    return f"{symbol}{value:,.2f}"

def create_kpi_card(label, value, delta=None):
    st.metric(label=label, value=value, delta=delta)
    
# main function
def main():
    st.markdown('<h1 class="main-header">🔍 Fraud Monitoring Dashboard</h1>', unsafe_allow_html=True)
    st.markdown("**Customer and Transaction platform**")
    st.markdown("---")
    
    if 'reset_customer' not in st.session_state:
        st.session_state.reset_customer = False
    if 'reset_transaction' not in st.session_state:
        st.session_state.reset_transaction = False

    # connect to db
    conn = get_db_connection()
    
    if conn is None:
        st.error("❌ Unable to connect to database. Please check that 'fraud_detection.db' exists.")
        st.info("Expected database file: `fraud_detection.db` with tables: `customers_clean`, `transactions_clean`, `master_data`")
        return
    
    # tabs for different sections
    tab1, tab2 = st.tabs([
        "👥 Customer Dashboard",
        "💳 Transaction Dashboard",
    ])
    
    # customer dashboard tab
    with tab1:
        st.markdown("<h2>👥 Customer Analytics</h2>", unsafe_allow_html=True)

        customer_df = load_customer_data(conn)

        # Store unfiltered data for global comparisons
        unfiltered_customer_df = customer_df.copy()
        
        # filters in sidebar
        st.sidebar.header("🔍 Customer Filters")
        
        # Reset button
        if st.sidebar.button("🔄 Reset All Filters", key="reset_customer_btn"):
            st.session_state.reset_customer = not st.session_state.reset_customer

        selected_country = st.sidebar.selectbox(
            "Home Country",
            ['All'] + sorted(customer_df['home_country'].dropna().unique()),
            key=f"country_{st.session_state.reset_customer}"
        )

        selected_gender = st.sidebar.selectbox(
            "Gender",
            ['All'] + sorted(customer_df['gender'].dropna().unique()),
            key=f"gender_{st.session_state.reset_customer}"
        )

        selected_account_type = st.sidebar.selectbox(
            "Account Type",
            ['All'] + sorted(customer_df['account_type'].dropna().unique()),
            key=f"account_{st.session_state.reset_customer}"
        )

        # apply filters
        filtered_df = customer_df.copy()

        if selected_country != 'All':
            filtered_df = filtered_df[filtered_df['home_country'] == selected_country]

        if selected_gender != 'All':
            filtered_df = filtered_df[filtered_df['gender'] == selected_gender]

        if selected_account_type != 'All':
            filtered_df = filtered_df[filtered_df['account_type'] == selected_account_type]

        

        # kpi metrics at top
        col1, col2, col3, col4 = st.columns(4)

        with col1:
            create_kpi_card("Total Customers", f"{filtered_df['customer_id'].nunique():,}")

        with col2:
            create_kpi_card(
                "Average Age",
                f"{filtered_df['age'].mean():.1f}" if not filtered_df.empty else "N/A"
            )

        with col3:
            create_kpi_card(
                "Average Balance",
                format_currency(
                    filtered_df['account_balance'].mean(),
                    country=selected_country
                ) if not filtered_df.empty else "N/A"
            )

        with col4:
            create_kpi_card(
                "Total Balance",
                format_currency(
                    filtered_df['account_balance'].sum(),
                    country=selected_country
                ) if not filtered_df.empty else "N/A"
            )

        st.markdown("---")

        # graphs section
        col1, col2 = st.columns(2)

        # age histogram
        with col1:
            st.subheader("📊 Age Distribution")
            fig = px.histogram(
                filtered_df,
                x="age",
                nbins=30,
                title="Customer Age Distribution",
                color_discrete_sequence=['#3498db']
            )
            fig.update_layout(height=400, plot_bgcolor='rgba(0,0,0,0)')
            st.plotly_chart(fig, use_container_width=True)

        # balance histogram
        with col2:
            st.subheader("💰 Account Balance Distribution")
            fig = px.histogram(
                filtered_df,
                x="account_balance",
                nbins=30,
                title="Account Balance Distribution",
                color_discrete_sequence=['#2ecc71']
            )
            fig.update_layout(height=400, plot_bgcolor='rgba(0,0,0,0)')
            st.plotly_chart(fig, use_container_width=True)

        col3, col4 = st.columns(2)

        # gender pie chart
        with col3:
            st.subheader("⚧ Gender Distribution")
            gender_counts = filtered_df['gender'].value_counts()
            fig = px.pie(
                values=gender_counts.values,
                names=gender_counts.index,
                hole=0.4,
                title="Customer Gender Distribution",
                color_discrete_sequence=['#9b59b6', '#e74c3c', '#f39c12']
            )
            fig.update_layout(height=400)
            st.plotly_chart(fig, use_container_width=True)

        # account type bar chart
        with col4:
            st.subheader("🏦 Account Type Breakdown")
            acc_counts = filtered_df['account_type'].value_counts()
            fig = px.bar(
                x=acc_counts.index,
                y=acc_counts.values,
                title="Customers by Account Type",
                color=acc_counts.index,
                color_discrete_sequence=['#e67e22', '#1abc9c', '#34495e']
            )
            fig.update_layout(height=400, xaxis_title="Account Type", yaxis_title="Customers", showlegend=False)
            st.plotly_chart(fig, use_container_width=True)

        # top countries bar chart
        if selected_country == "All":
            st.subheader("🌍 Top Countries by Customers")

            country_counts = (
                filtered_df['home_country']
                .value_counts()
                .head(10)
            )

            fig = px.bar(
                x=country_counts.values,
                y=country_counts.index,
                orientation="h",
                title="Top 10 Countries"
            )

            fig.update_layout(height=400)
            st.plotly_chart(fig, use_container_width=True)

        else:
            st.subheader(f"🌍 {selected_country} — Global Context")

            col1, col2 = st.columns(2)

            # Country Rank
            country_rank_series = (
                customer_df['home_country']
                .value_counts()
                .rank(method="dense", ascending=False)
            )

            country_rank = int(country_rank_series.loc[selected_country])
            total_countries = customer_df['home_country'].nunique()

            with col1:
                st.metric(
                    "🌐 Global Rank (by Customers)",
                    f"#{country_rank} / {total_countries}"
                )

            # Share of Customer Base
            country_customers = filtered_df['customer_id'].nunique()
            total_customers = customer_df['customer_id'].nunique()
            share_pct = (country_customers / total_customers) * 100

            with col2:
                st.metric(
                    "👥 Share of Total Customers",
                    f"{share_pct:.2f}%"
                )

            # Avg Balance Comparison (Country vs Global)
            if selected_country != "All":
                if not filtered_df.empty and not unfiltered_customer_df.empty:
                    # Country mean from filtered data
                    country_mean = filtered_df["account_balance"].mean()
                    
                    # Global mean from completely unfiltered data
                    global_mean = unfiltered_customer_df["account_balance"].mean()

                    # Check if there's a meaningful difference
                    if abs(country_mean - global_mean) < 1e-6:
                        st.info(
                            "ℹ️ Selected country average is equal to global average for current data."
                        )
                    else:
                        comparison_df = pd.DataFrame({
                            "Group": [f"{selected_country}", "Global Average"],
                            "Average Balance": [country_mean, global_mean]
                        })

                        fig = px.bar(
                            comparison_df,
                            x="Group",
                            y="Average Balance",
                            text_auto=".2s",
                            title=f"💰 Average Account Balance — {selected_country} vs Global",
                            color="Group",
                            color_discrete_sequence=['#3498db', '#95a5a6']
                        )

                        fig.update_layout(
                            height=450,
                            showlegend=False,
                            plot_bgcolor="rgba(0,0,0,0)"
                        )
                        
                        # Add value labels on bars
                        fig.update_traces(texttemplate='%{y:,.0f}', textposition='outside')

                        st.plotly_chart(fig, use_container_width=True)
                        
                        # Show the difference
                        diff = country_mean - global_mean
                        diff_pct = (diff / global_mean) * 100
                        
                        if diff > 0:
                            st.success(f"💰 {selected_country} customers have {diff_pct:.1f}% higher average balance than global average")
                        else:
                            st.warning(f"💰 {selected_country} customers have {abs(diff_pct):.1f}% lower average balance than global average")
                else:
                    st.warning("⚠️ Insufficient data for comparison.")
            else:
                st.info("🌍 Select a specific country to see global comparison.")

        # data table
        st.subheader("📋 Customer Data Table")
        st.dataframe(
            filtered_df.sort_values("account_balance", ascending=False).head(100),
            use_container_width=True
        )

    # transaction dashboard tab
    with tab2:
        st.markdown("<h2>💳 Transaction Analytics</h2>", unsafe_allow_html=True)

        transaction_df = load_transaction_data(conn)

        # convert to datetime
        transaction_df['timestamp'] = pd.to_datetime(transaction_df['timestamp'])
        transaction_df['Date'] = pd.to_datetime(transaction_df['Date'])

        # sidebar filters
        st.sidebar.header("🔍 Transaction Filters")

        # Reset button
        if st.sidebar.button("🔄 Reset All Filters", key="reset_transaction_btn"):
            st.session_state.reset_transaction = not st.session_state.reset_transaction

        # year filter
        years = sorted(transaction_df['Year'].dropna().unique().tolist())
        year_options = ['All'] + years

        default_year = 2024

        default_index = (
            year_options.index(default_year)
            if default_year in year_options
            else 0
        )

        selected_year = st.sidebar.selectbox(
            "Select Year",
            options=year_options,
            index=default_index,
            key=f"year_{st.session_state.reset_transaction}"
        )

        # month filter
        df_for_months = transaction_df.copy()

        if selected_year != 'All':
            df_for_months = df_for_months[df_for_months['Year'] == selected_year]

        month_df = (
            df_for_months[['Month_Number', 'Month_Name']]
            .drop_duplicates()
            .sort_values('Month_Number')
        )

        month_options = ['All'] + month_df['Month_Name'].tolist()

        selected_month = st.sidebar.selectbox(
            "Select Month",
            options=month_options,
            key=f"month_{st.session_state.reset_transaction}"
        )

        if selected_year != 'All':
            transaction_df = transaction_df[transaction_df['Year'] == selected_year]

        if selected_month != 'All':
            transaction_df = transaction_df[transaction_df['Month_Name'] == selected_month]

        # transaction type filter
        selected_type = st.sidebar.selectbox("Transaction Type",['All'] + sorted(transaction_df['transaction_type'].unique()),key=f"type_{st.session_state.reset_transaction}")
        if selected_type != 'All':
            transaction_df = transaction_df[transaction_df['transaction_type'] == selected_type]

        # device type filter
        selected_device = st.sidebar.selectbox(
            "Device Type",
            ['All'] + sorted(transaction_df['device_type'].unique()),
            key=f"device_{st.session_state.reset_transaction}"
        )
        if selected_device != 'All':
            transaction_df = transaction_df[transaction_df['device_type'] == selected_device]

        # international filter
        intl_filter = st.sidebar.selectbox(
            "International Transaction",
            ['All', True, False],
            key=f"intl_{st.session_state.reset_transaction}"
        )
        if intl_filter != 'All':
            transaction_df = transaction_df[transaction_df['is_international'] == intl_filter]

        # country filter
        coun_filter = st.sidebar.selectbox(
            "Location Country",
            ['All'] + sorted(transaction_df['location_country'].unique()),
            key=f"location_{st.session_state.reset_transaction}"
        )
        if coun_filter != 'All':
            transaction_df = transaction_df[transaction_df['location_country'] == coun_filter]

        country_for_format = coun_filter if coun_filter != "All" else None

        # kpi cards
        col1, col2, col3, col4 = st.columns(4)

        with col1:
            create_kpi_card("Total Transactions", f"{len(transaction_df):,}")

        with col2:
            create_kpi_card(
                "Total Amount",
                format_currency(
                    transaction_df['amount'].sum(),
                    country=country_for_format
                )
            )

        with col3:
            create_kpi_card(
                "Avg Transaction",
                format_currency(
                    transaction_df['amount'].mean(),
                    country=country_for_format
                )
            )

        with col4:
            fraud_rate = transaction_df['is_fraud'].mean() * 100
            create_kpi_card("Fraud Rate", f"{fraud_rate:.2f}%")

        st.markdown("---")

        # time series charts
        col1, col2 = st.columns(2)

        with col1:
            st.subheader("📈 Transactions Over Time")
            daily_tx = transaction_df.groupby('Date').size().reset_index(name='count')
            fig = px.line(daily_tx, x='Date', y='count', markers=True)
            fig.update_traces(line_color='#3498db', marker=dict(size=6, color='#e74c3c'))
            fig.update_layout(height=400, plot_bgcolor='rgba(0,0,0,0)')
            st.plotly_chart(fig, use_container_width=True)

        with col2:
            st.subheader("💰 Amount Over Time")
            daily_amt = transaction_df.groupby('Date')['amount'].sum().reset_index()
            fig = px.area(daily_amt, x='Date', y='amount')
            fig.update_traces(fillcolor='rgba(46, 204, 113, 0.3)', line=dict(color='#2ecc71', width=2))
            fig.update_layout(height=400, plot_bgcolor='rgba(0,0,0,0)')
            st.plotly_chart(fig, use_container_width=True)

        # distribution charts
        col3, col4 = st.columns(2)

        with col3:
            st.subheader("📊 Amount Distribution")
            fig = px.histogram(transaction_df, x='amount', nbins=50, color_discrete_sequence=['#9b59b6'])
            fig.update_layout(height=400, plot_bgcolor='rgba(0,0,0,0)')
            st.plotly_chart(fig, use_container_width=True)

        with col4:
            st.subheader("🏷️ Transaction Type Breakdown")
            type_counts = transaction_df['transaction_type'].value_counts()
            fig = px.pie(values=type_counts.values, names=type_counts.index, hole=0.3,
                        color_discrete_sequence=['#e74c3c', '#3498db', '#2ecc71', '#f39c12', '#9b59b6'])
            fig.update_layout(height=400)
            st.plotly_chart(fig, use_container_width=True)

        # behavioral patterns
        st.subheader("⏰ Transaction Behavior Patterns")

        col1, col2 = st.columns(2)

        with col1:
            hourly_counts = transaction_df['Hour of the day'].value_counts().sort_index()
            fig = px.bar(
                x=hourly_counts.index,
                y=hourly_counts.values,
                labels={'x': 'Hour', 'y': 'Transactions'},
                title="Transactions by Hour"
            )
            fig.update_layout(height=350, showlegend=False)
            st.plotly_chart(fig, use_container_width=True)

        with col2:
            day_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
            day_counts = transaction_df['Day of Week'].value_counts().reindex(day_order)
            fig = px.bar(
                x=day_counts.index,
                y=day_counts.values,
                labels={'x': 'Day', 'y': 'Transactions'},
                title="Transactions by Day"
            )
            fig.update_layout(height=350, showlegend=False)
            st.plotly_chart(fig, use_container_width=True)

        # fraud insights
        st.subheader("🚨 Fraud Insights")

        col1, col2 = st.columns(2)

        with col1:
            fraud_counts = transaction_df['is_fraud'].value_counts()
            fig = px.pie(
                values=fraud_counts.values,
                names=['Legit', 'Fraud'],
                title="Fraud vs Legit Transactions",
                hole=0.4,
                color_discrete_sequence=['#2ecc71', '#e74c3c']
            )
            fig.update_layout(height=350)
            st.plotly_chart(fig, use_container_width=True)

        with col2:
            intl_fraud = transaction_df.groupby('is_international')['is_fraud'].mean().reset_index()
            fig = px.bar(
                intl_fraud,
                x='is_international',
                y='is_fraud',
                title="Fraud Rate: International vs Domestic",
                labels= {'is_international': 'International','is_fraud': 'Fraud'}
            )
            fig.update_layout(height=350, yaxis_tickformat=".2%", showlegend=False)
            st.plotly_chart(fig, use_container_width=True)

        # transaction table
        st.subheader("📋 Transaction Data Table")
        st.dataframe(
            transaction_df.sort_values('amount', ascending=False).head(100),
            use_container_width=True
        )


# run the app
if __name__ == "__main__":
    main()