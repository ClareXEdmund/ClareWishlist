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

# 加载数据
@st.cache_data(ttl=60)
def load_data():
    return pd.read_csv(DATA_FILE, encoding="utf-8-sig")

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

# -------------------------- 3. 管理愿望清单（核心修复部分） --------------------------
st.subheader("📋 愿望清单管理")

if df.empty:
    st.info("清单是空的，快去添加你的第一个愿望吧！")
else:
    tab_current, tab_short, tab_long = st.tabs(["📍 现阶段", "⏳ 短期", "🔮 长期"])
    
    def display_manage_tab(df_tab, stage_name):
        if df_tab.empty:
            st.info(f"暂无{stage_name}愿望")
            return
        
        # 【核心修复】确保索引是连续的，并且我们能追踪到原始行
        for _, row in df_tab.iterrows():
            # 找到这一行在原始 df 中的唯一匹配（通过所有列的值匹配，避免索引混乱）
            # 这里我们用一个更安全的方式：先获取当前行的唯一标识
            item_name = row["物品名称"]
            item_price = row["单价"]
            item_stage = row["购买阶段"]
            
            # 在原始 df 中找到对应的索引位置
            # 为了避免重复，我们结合名称、价格和当前阶段来定位
            match_mask = (
                (df["物品名称"] == item_name) & 
                (df["单价"] == item_price) & 
                (df["购买阶段"] == item_stage)
            )
            
            if not match_mask.any():
                continue # 如果找不到匹配项（可能刚被修改过），跳过
            
            original_idx = df[match_mask].index[0]
            
            with st.container(border=True):
                col_main, col_status, col_stage_switch, col_delete = st.columns([4, 1, 2, 1])
                
                with col_main:
                    if row["购买状态"]:
                        st.markdown(f"~~🔴 **{row['物品名称']}**~~ (已购买)")
                    else:
                        st.markdown(f"🔵 **{row['物品名称']}**")
                    st.caption(f"💴 单价: ¥{row['单价']:.2f} | 数量: {int(row['数量'])} | 总价: ¥{row['单条总价']:.2f}")
                    if pd.notna(row["购买平台"]) and row["购买平台"]:
                        st.caption(f"🛒 平台: {row['购买平台']}")
                    if pd.notna(row["备注"]) and row["备注"]:
                        st.caption(f"📝 备注: {row['备注']}")
                
                with col_status:
                    # 使用 original_idx 生成唯一的 key
                    new_status = st.checkbox("已购买", value=bool(row["购买状态"]), key=f"status_{original_idx}")
                    if new_status != bool(row["购买状态"]):
                        df.at[original_idx, "购买状态"] = new_status
                        save_data(df)
                        st.rerun()
                
                with col_stage_switch:
                    new_stage = st.selectbox(
                        "调整阶段",
                        ["现阶段", "短期", "长期"],
                        index=["现阶段", "短期", "长期"].index(row["购买阶段"]),
                        key=f"stage_{original_idx}"
                    )
                    if new_stage != row["购买阶段"]:
                        df.at[original_idx, "购买阶段"] = new_stage
                        save_data(df)
                        st.rerun()
                
                with col_delete:
                    if st.button("🗑️", key=f"delete_{original_idx}"):
                        df.drop(original_idx, inplace=True)
                        df.reset_index(drop=True, inplace=True)
                        save_data(df)
                        st.rerun()

    with tab_current:
        display_manage_tab(df[df["购买阶段"] == "现阶段"], "现阶段")
    with tab_short:
        display_manage_tab(df[df["购买阶段"] == "短期"], "短期")
    with tab_long:
        display_manage_tab(df[df["购买阶段"] == "长期"], "长期")
        