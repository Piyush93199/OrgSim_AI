"""Streamlit read-only company database explorer."""
import io
import pandas as pd
import streamlit as st
from database_explorer_service import metadata,tables,columns,keys,browse

def render():
    st.title('Database Explorer')
    st.caption('Read-only inspection of the Main company database.')
    source='Main'
    try:
        info=metadata(source)
        st.success('Connected to '+str(info['database']))
        a,b,c=st.columns(3)
        a.metric('Database',str(info['database']))
        b.metric('User',str(info['username']))
        c.metric('Port',str(info['port'] or 'local'))
        with st.expander('Connection information'):
            st.write({'Host':info['host'] or 'local socket','Version':info['version']})
        available=tables(source)
        if not available:
            st.info('No readable tables found.');return
        selected=st.selectbox('Table',range(len(available)),format_func=lambda i: available[i]['table_schema']+'.'+available[i]['table_name'],key='dbx_table')
        schema=available[selected]['table_schema']; table=available[selected]['table_name']
        cols=columns(source,schema,table)
        with st.expander('Columns and relationships'):
            st.dataframe(pd.DataFrame(cols),hide_index=True,width='stretch')
            st.write('Primary and foreign keys')
            st.dataframe(pd.DataFrame(keys(source,schema,table)),hide_index=True,width='stretch')
        names=[c['column_name'] for c in cols]
        left,right=st.columns(2)
        filter_col=left.selectbox('Search column',['(None)']+names,key=f'dbx_filter_col_{schema}_{table}')
        search=right.text_input('Contains text',key='dbx_search')
        size=st.selectbox('Rows per page',[10,25,50,100],index=1,key='dbx_size')
        page=st.number_input('Page',min_value=1,value=1,step=1,key=f'dbx_page_{schema}_{table}')
        if st.button('Refresh table'):
            st.rerun()
        total,rows=browse(source,schema,table,page,size,None if filter_col=='(None)' else filter_col,search)
        st.caption(f'{total} matching rows; showing page {page}')
        df=pd.DataFrame(rows,columns=names)
        st.dataframe(df,hide_index=True,width='stretch')
        csv=df.to_csv(index=False).encode('utf-8-sig')
        st.download_button('Download visible page as CSV',csv,file_name=f'{table}_page_{page}.csv',mime='text/csv')
        st.caption('Only the visible page is exported. No SQL editing or database writes are available.')
    except Exception as exc:
        st.error('Unable to browse this database. Check the connection and read permissions.')
        with st.expander('Technical details'):
            st.code(type(exc).__name__+': '+str(exc).split('password')[0][:350])
