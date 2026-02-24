import streamlit as st
import pandas as pd
import os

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
@st.cache_data(ttl=60)  # 加个缓存，提高加载速度
def load_data():
    return pd.read_csv(DATA_FILE, encoding="utf-8-sig")

# 保存数据
def save_data(df):
    df.to_csv(DATA_FILE, index=False, encoding="utf-8-sig")
    st.cache_data.clear()  # 保存后清除缓存，确保下次加载最新数据

# -------------------------- 页面布局 --------------------------
st.set_page_config(page_title="我的愿望清单", page_icon="🛒", layout="wide")
st.title("🛒 我的愿望清单")

# 加载当前数据
df = load_data()

# -------------------------- 1. 顶部汇总看板 --------------------------
st.subheader("📊 金额汇总")
col1, col2, col3, col4 = st.columns(4)

# 计算各项金额
if not df.empty:
    # 待购金额（未购买状态）
    current_pending = df[(df["购买阶段"] == "现阶段") & (df["购买状态"] == False)]["单条总价"].sum()
    short_pending = df[(df["购买阶段"] == "短期") & (df["购买状态"] == False)]["单条总价"].sum()
    long_pending = df[(df["购买阶段"] == "长期") & (df["购买状态"] == False)]["单条总价"].sum()
    # 已购金额
    purchased_total = df[df["购买状态"] == True]["单条总价"].sum()
else:
    current_pending = short_pending = long_pending = purchased_total = 0.0

# 显示汇总卡片
col1.metric("现阶段待购", f"¥{current_pending:.2f}")
col2.metric("短期待购", f"¥{short_pending:.2f}")
col3.metric("长期待购", f"¥{long_pending:.2f}")
col4.metric("已购买总支出", f"¥{purchased_total:.2f}", delta_color="inverse")

st.divider()

# -------------------------- 2. 左侧：添加新物品（核心修改：用 form 包裹，自动清空） --------------------------
with st.expander("➕ 添加新愿望", expanded=True):
    # 【核心修改】在这里用 st.form 包裹所有输入框
    with st.form("add_wish_form", clear_on_submit=True):  # clear_on_submit=True 是关键！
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
        
        # 【核心修改】提交按钮必须放在 form 里面，且用 st.form_submit_button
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
                # 追加到数据并保存
                df_new = pd.concat([df, pd.DataFrame([new_item])], ignore_index=True)
                save_data(df_new)
                st.success(f"✅ 已添加：{name}")
                st.rerun()

st.divider()

# -------------------------- 3. 右侧：管理愿望清单（分阶段标签页） --------------------------
st.subheader("📋 愿望清单管理")

if df.empty:
    st.info("清单是空的，快去添加你的第一个愿望吧！")
else:
    # 三个标签页：现阶段、短期、长期
    tab_current, tab_short, tab_long = st.tabs(["📍 现阶段", "⏳ 短期", "🔮 长期"])
    
    # 定义一个通用的展示与编辑函数
    def display_manage_tab(df_tab, stage_name):
        if df_tab.empty:
            st.info(f"暂无{stage_name}愿望")
            return
        
        # 遍历每个物品进行展示和编辑
        for idx, row in df_tab.iterrows():
            with st.container(border=True):
                # 第一行：名称 + 核心操作
                col_main, col_status, col_stage_switch, col_delete = st.columns([4, 1, 2, 1])
                
                with col_main:
                    # 显示已购状态样式
                    if row["购买状态"]:
                        st.markdown(f"~~🔴 **{row['物品名称']}**~~ (已购买)")
                    else:
                        st.markdown(f"🔵 **{row['物品名称']}**")
                    # 显示价格和平台
                    st.caption(f"💴 单价: ¥{row['单价']:.2f} | 数量: {int(row['数量'])} | 总价: ¥{row['单条总价']:.2f}")
                    if pd.notna(row["购买平台"]) and row["购买平台"]:
                        st.caption(f"🛒 平台: {row['购买平台']}")
                    if pd.notna(row["备注"]) and row["备注"]:
                        st.caption(f"📝 备注: {row['备注']}")
                
                with col_status:
                    # 购买状态复选框
                    new_status = st.checkbox("已购买", value=row["购买状态"], key=f"status_{idx}")
                    if new_status != row["购买状态"]:
                        df.at[idx, "购买状态"] = new_status
                        save_data(df)
                        st.rerun()
                
                with col_stage_switch:
                    # 切换阶段下拉框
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
                    # 删除按钮
                    if st.button("🗑️", key=f"delete_{idx}"):
                        df = df.drop(idx).reset_index(drop=True)
                        save_data(df)
                        st.rerun()

    # 在各个标签页中调用函数
    with tab_current:
        display_manage_tab(df[df["购买阶段"] == "现阶段"], "现阶段")
    with tab_short:
        display_manage_tab(df[df["购买阶段"] == "短期"], "短期")
    with tab_long:
        display_manage_tab(df[df["购买阶段"] == "长期"], "长期")