import requests
import yfinance as yf
import json
from datetime import datetime

def get_shfe_price_sina_kline():
    """
    從新浪財經 'K線圖數據' 接口獲取上海白銀價格。
    改進：添加 headers 和更好的錯誤處理
    """
    print("   [系統] 連接新浪財經 K 線中心...")
    
    # 添加 headers 避免被反爬蟲機制阻擋
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
        'Referer': 'https://finance.sina.com.cn/'
    }
    
    # symbol=ag0 代表白銀連續合約
    url = "https://stock2.finance.sina.com.cn/futures/api/json.php/IndexService.getInnerFuturesDailyKLine?symbol=ag0"
    
    try:
        response = requests.get(url, headers=headers, timeout=10)
        
        # 檢查狀態碼
        if response.status_code != 200:
            print(f"   ⚠️ HTTP 狀態碼: {response.status_code}")
            return None
        
        # 打印原始回應（除錯用）
        print(f"   [除錯] 回應前 100 字: {response.text[:100]}")
        
        # 解析 JSON
        data = response.json()
        
        if data and isinstance(data, list) and len(data) > 0:
            last_record = data[-1]
            
            # 檢查必要的欄位
            if 'd' not in last_record or 'c' not in last_record:
                print(f"   ⚠️ 數據格式異常: {last_record}")
                return None
            
            date = last_record['d']
            close_price = float(last_record['c'])
            
            print(f"   ✅ 鎖定合約: ag0 (白銀連續)")
            print(f"   ✅ 數據日期: {date}")
            return close_price
        else:
            print("   ⚠️ API 回傳空列表或格式錯誤")
            print(f"   [除錯] 數據類型: {type(data)}, 內容: {data}")
            return None

    except json.JSONDecodeError as e:
        print(f"   ❌ JSON 解析失敗: {e}")
        print(f"   [除錯] 回應內容: {response.text[:300]}")
        return None
    except requests.exceptions.Timeout:
        print(f"   ❌ 連線逾時 (超過 10 秒)")
        return None
    except requests.exceptions.RequestException as e:
        print(f"   ❌ 網路請求失敗: {e}")
        return None
    except Exception as e:
        print(f"   ❌ 未知錯誤: {e}")
        import traceback
        traceback.print_exc()
        return None


def get_shfe_price_alternative():
    """
    備用方案：使用東方財富網 API
    """
    print("   [備用] 嘗試東方財富網...")
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    }
    
    # 上海期貨交易所白銀主力合約
    url = "http://push2.eastmoney.com/api/qt/stock/get?secid=113.agm&fields=f43,f44,f45,f46,f47,f48,f60,f170"
    
    try:
        response = requests.get(url, headers=headers, timeout=10)
        data = response.json()
        
        if data.get('data'):
            # f43 是最新價
            price = data['data'].get('f43')
            if price:
                print(f"   ✅ 東方財富網價格: ¥{price}")
                return float(price)
    except Exception as e:
        print(f"   ❌ 東方財富網抓取失敗: {e}")
    
    return None


def main():
    print("\n" + "="*50)
    print("🪙  白銀價差監測系統 (改進版)")
    print("="*50)
    print(f"執行時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()

    # ==============================
    # 1. 抓取 COMEX 美國白銀
    # ==============================
    print("【步驟 1】查詢 COMEX 美國白銀 (yfinance)...")
    price_comex = 0.0
    try:
        silver = yf.Ticker("SI=F")
        # 抓取最近 7 天資料確保有數據
        hist = silver.history(period="7d")
        
        if not hist.empty:
            price_comex = hist['Close'].iloc[-1]
            last_date = hist.index[-1].strftime('%Y-%m-%d')
            print(f"   ✅ COMEX 價格: ${price_comex:.2f} (日期: {last_date})")
        else:
            print("   ❌ COMEX 數據為空，請檢查網路連線")
            return
    except Exception as e:
        print(f"   ❌ COMEX 抓取失敗: {e}")
        print("   💡 建議：檢查是否已安裝 yfinance (pip install yfinance)")
        return

    # ==============================
    # 2. 抓取 SHFE 上海白銀
    # ==============================
    print("\n【步驟 2】查詢 SHFE 上海白銀...")
    
    # 先嘗試新浪
    price_shfe_rmb = get_shfe_price_sina_kline()
    
    # 如果失敗，嘗試備用方案
    if not price_shfe_rmb:
        price_shfe_rmb = get_shfe_price_alternative()
    
    # 如果還是失敗，手動輸入
    if not price_shfe_rmb:
        print("\n   ⚠️ 自動抓取失敗，請手動輸入")
        try:
            manual = input("   👉 請輸入上海白銀價格 (人民幣/公斤): ")
            price_shfe_rmb = float(manual)
            print(f"   ✅ 手動輸入價格: ¥{price_shfe_rmb:.0f}")
        except (ValueError, KeyboardInterrupt):
            print("   ⚠️ 使用預設值 ¥6,150")
            price_shfe_rmb = 6150.0

    # ==============================
    # 3. 獲取匯率
    # ==============================
    print("\n【步驟 3】查詢匯率 (USD/CNY)...")
    try:
        # 正確的匯率代碼
        rate_data = yf.Ticker("USDCNY=X").history(period="5d")
        
        if not rate_data.empty:
            rate_usdcny = rate_data['Close'].iloc[-1]
            rate_date = rate_data.index[-1].strftime('%Y-%m-%d')
            print(f"   ✅ 匯率: {rate_usdcny:.4f} (日期: {rate_date})")
        else:
            raise Exception("匯率數據為空")
    except Exception as e:
        rate_usdcny = 7.28
        print(f"   ⚠️ 匯率抓取失敗，使用預設值: {rate_usdcny}")
        print(f"   [錯誤] {e}")

    # ==============================
    # 4. 計算價差
    # ==============================
    print("\n【步驟 4】計算價差...")
    
    # 轉換單位：1 公斤 = 32.1507466 盎司
    kg_to_oz = 32.1507466
    shfe_usd_oz = (price_shfe_rmb / rate_usdcny) / kg_to_oz
    spread = shfe_usd_oz - price_comex
    spread_pct = (spread / price_comex) * 100

    # ==============================
    # 5. 顯示結果
    # ==============================
    print("\n" + "="*50)
    print("📊 監測結果")
    print("="*50)
    print(f"🇺🇸 COMEX (美國):  ${price_comex:.2f} / 盎司")
    print(f"🇨🇳 SHFE (上海):   ${shfe_usd_oz:.2f} / 盎司")
    print(f"                  (¥{price_shfe_rmb:.0f} / 公斤)")
    print("-" * 50)
    print(f"💱 匯率:          {rate_usdcny:.4f} (USD/CNY)")
    print("-" * 50)
    print(f"💰 價差:          ${spread:+.2f} ({spread_pct:+.2f}%)")
    print()
    
    # 訊號判斷
    if spread > 2.5:
        print("🚀 【訊號】極度溢價！上海比美國貴很多")
        print("   💡 可能原因：中國需求強勁、進口限制、資本管制")
    elif spread > 1.0:
        print("📈 【訊號】溢價（上海較貴）")
        print("   💡 屬於正常範圍內的溢價")
    elif spread < -1.0:
        print("📉 【訊號】折價（美國較貴）")
        print("   💡 可能原因：美元走強、中國需求疲軟")
    else:
        print("⚖️  【訊號】正常區間")
        print("   💡 兩市場價格基本持平")
    
    print("="*50)
    print()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n程式已中斷")
    except Exception as e:
        print(f"\n❌ 程式執行錯誤: {e}")
        import traceback
        traceback.print_exc()
