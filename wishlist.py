import streamlit as st
import pandas as pd
import os
from datetime import datetime

# -------------------------- 配置与数据初始化 --------------------------
DATA_FILE = "wishlist_data.csv"

# 初始化数据文件
if not os.path.exists(DATA_FILE):
    df_empty = pd.DataFrame(columns=[
        "物品名称", "购买平台", "单价", "数量", "单条总价", 
        "购买阶段", "购买状态", "备注"
    ])
    df_empty.to_csv(DATA_FILE, index=False, encoding="utf-8-sig")

# 加载数据（关键：强制重置索引，确保索引唯一且连续）
def load_data():
    df = pd.read_csv(DATA_FILE, encoding="utf-8-sig")
    # 确保数据类型正确
    if not df.empty:
        df["单价"] = pd.to_numeric(df["单价"], errors="coerce").fillna(0)
        df["数量"] = pd.to_numeric(df["数量"], errors="coerce").fillna(1)
        df["单条总价"] = pd.to_numeric(df["单条总价"], errors="coerce").fillna(0)
        df["购买状态"] = df["购买状态"].fillna(False).astype(bool)
        df["备注"] = df["备注"].fillna("") # 把空备注变成空字符串，避免报错
    return df.reset_index(drop=True)

# 保存数据
def save_data(df):
    df.to_csv(DATA_FILE, index=False, encoding="utf-8-sig")
    st.cache_data.clear()

# -------------------------- 页面布局 --------------------------
st.set_page_config(page_title="我的愿望清单", page_icon="🛒", layout="wide")
st.title("🛒 我的愿望清单")

# 加载当前数据
df = load_data()

# -------------------------- 1. 顶部汇总看板 + 下载备份按钮 --------------------------
st.subheader("📊 金额汇总")
col1, col2, col3, col4, col5 = st.columns([1, 1, 1, 1, 1.2])

# 计算各项金额
if not df.empty:
    current_pending = df[(df["购买阶段"] == "现阶段") & (df["购买状态"] == False)]["单条总价"].sum()
    short_pending = df[(df["购买阶段"] == "短期") & (df["购买状态"] == False)]["单条总价"].sum()
    long_pending = df[(df["购买阶段"] == "长期") & (df["购买状态"] == False)]["单条总价"].sum()
    purchased_total = df[df["购买状态"] == True]["单条总价"].sum()
else:
    current_pending = short_pending = long_pending = purchased_total = 0.0

col1.metric("现阶段待购", f"¥{current_pending:.2f}")
col2.metric("短期待购", f"¥{short_pending:.2f}")
col3.metric("长期待购", f"¥{long_pending:.2f}")
col4.metric("已购买总支出", f"¥{purchased_total:.2f}")

# 下载备份按钮
with col5:
    st.write("")
    st.write("")
    if not df.empty:
        backup_filename = f"愿望清单备份_{datetime.now().strftime('%Y-%m-%d')}.csv"
        csv_data = df.to_csv(index=False, encoding="utf-8-sig").encode("utf-8-sig")
        
        st.download_button(
            label="📥 下载当前数据备份",
            data=csv_data,
            file_name=backup_filename,
            mime="text/csv",
            type="secondary"
        )
    else:
        st.info("暂无数据可下载")

st.divider()

# -------------------------- 2. 添加新物品 --------------------------
with st.expander("➕ 添加新愿望", expanded=True):
    with st.form("add_wish_form", clear_on_submit=True):
        col_name, col_platform = st.columns(2)
        with col_name:
            name = st.text_input("物品名称 *", placeholder="例如：iPhone 16 Pro")
        with col_platform:
            platform = st.text_input("购买平台", placeholder="例如：京东、淘宝、线下")
        
        col_price, col_qty, col_stage = st.columns(3)
        with col_price:
            price = st.number_input("单价 *", min_value=0.0, step=0.01, format="%.2f")
        with col_qty:
            qty = st.number_input("数量 *", min_value=1, step=1, value=1)
        with col_stage:
            stage = st.selectbox("购买阶段 *", ["现阶段", "短期", "长期"])
        
        note = st.text_area("备注（可选）", placeholder="降价提醒、目标时间等...")
        
        submitted = st.form_submit_button("添加到清单", type="primary")
        
        if submitted:
            if not name or price <= 0:
                st.error("请填写必填项（物品名称、单价）！")
            else:
                new_item = {
                    "物品名称": name,
                    "购买平台": platform,
                    "单价": price,
                    "数量": qty,
                    "单条总价": price * qty,
                    "购买阶段": stage,
                    "购买状态": False,
                    "备注": note
                }
                df_new = pd.concat([df, pd.DataFrame([new_item])], ignore_index=True)
                save_data(df_new)
                st.success(f"✅ 已添加：{name}")
                st.rerun()

st.divider()

# -------------------------- 3. 管理愿望清单（最稳健写法） --------------------------
st.subheader("📋 愿望清单管理")

if df.empty:
    st.info("清单是空的，快去添加你的第一个愿望吧！")
else:
    tab_current, tab_short, tab_long = st.tabs(["📍 现阶段", "⏳ 短期", "🔮 长期"])
    
    def display_manage_tab(target_stage):
        # 直接在函数内部筛选，不传递副本
        filtered_df = df[df["购买阶段"] == target_stage]
        
        if filtered_df.empty:
            st.info(f"暂无{target_stage}愿望")
            return
        
        # 遍历筛选后的行，但使用原始 df 的索引
        for idx in filtered_df.index:
            row = df.loc[idx]
            
            with st.container(border=True):
                col_main, col_status, col_stage_switch, col_delete = st.columns([4, 1, 2, 1])
                
                with col_main:
                    if row["购买状态"]:
                        st.markdown(f"~~🔴 **{row['物品名称']}**~~ (已购买)")
                    else:
                        st.markdown(f"🔵 **{row['物品名称']}**")
                    
                    st.caption(f"💴 单价: ¥{row['单价']:.2f} | 数量: {int(row['数量'])} | 总价: ¥{row['单条总价']:.2f}")
                    
                    # 安全显示平台
                    if pd.notna(row["购买平台"]) and str(row["购买平台"]).strip() != "":
                        st.caption(f"🛒 平台: {row['购买平台']}")
                    
                    # 安全显示备注（关键修复）
                    if pd.notna(row["备注"]) and str(row["备注"]).strip() != "":
                        st.caption(f"📝 备注: {row['备注']}")
                
                with col_status:
                    new_status = st.checkbox("已购买", value=bool(row["购买状态"]), key=f"status_{idx}")
                    if new_status != bool(row["购买状态"]):
                        df.at[idx, "购买状态"] = new_status
                        save_data(df)
                        st.rerun()
                
                with col_stage_switch:
                    new_stage = st.selectbox(
                        "调整阶段",
                        ["现阶段", "短期", "长期"],
                        index=["现阶段", "短期", "长期"].index(row["购买阶段"]),
                        key=f"stage_{idx}"
                    )
                    if new_stage != row["购买阶段"]:
                        df.at[idx, "购买阶段"] = new_stage
                        save_data(df)
                        st.rerun()
                
                with col_delete:
                    if st.button("🗑️", key=f"delete_{idx}"):
                        df.drop(idx, inplace=True)
                        df.reset_index(drop=True, inplace=True)
                        save_data(df)
                        st.rerun()

    with tab_current:
        display_manage_tab("现阶段")
    with tab_short:
        display_manage_tab("短期")
    with tab_long:
        display_manage_tab("长期")