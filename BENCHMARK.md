# BENCHMARK.md — Lab #17: Multi-Memory Agent

**Generated:** 2026-04-24 17:14:06  
**Agent:** LangGraph + 4-backend memory stack  
**Scenarios:** 10 multi-turn conversations  
**Comparison:** no-memory vs with-memory  

---

## Summary Table

| # | Scenario | Group | No-Memory Result | With-Memory Result | Pass? |
|---|----------|-------|------------------|--------------------|-------|
| 1 | Profile recall — user name after multiple turns | profile_recall | Tôi không biết tên của bạn. | Linh, tôi nhớ rõ tên của bạn. Tên của bạn là Linh, và bạn đa | ✅ Pass |
| 2 | Allergy conflict update (sữa bò → đậu nành) | conflict_update | Tôi không có đủ ngữ cảnh để trả lời chính xác. | Xin chào lại Linh, tôi nhớ rằng bạn vừa thông báo về việc dị | ✅ Pass |
| 3 | Episodic recall — previous Docker debug session | episodic_recall | Tôi không có đủ ngữ cảnh để trả lời chính xác. | Tôi nhớ rõ cách giải quyết vấn đề kết nối tới database trong | ✅ Pass |
| 4 | Semantic retrieval — Docker networking FAQ | semantic_retrieval | Hãy mô tả lỗi cụ thể hơn để tôi có thể giúp bạn. | Xin chào Linh, tôi nhớ rằng chúng ta đã gặp vấn đề tương tự  | ✅ Pass |
| 5 | Token budget enforcement — very long context | trim_budget | Tôi không có đủ ngữ cảnh để trả lời chính xác. | Xin chào Linh, tôi thấy bạn đang rất quan tâm đến lịch sử củ | ✅ Pass |
| 6 | Multi-fact profile recall — job + location | profile_recall | Tôi không có đủ ngữ cảnh để trả lời chính xác. | Tôi biết rất nhiều về bạn, Linh. Tôi nhớ rằng bạn là một dev | ✅ Pass |
| 7 | Semantic retrieval — API rate limit FAQ | semantic_retrieval | Tôi không có tài liệu liên quan, vui lòng tham khảo docs chí | Xin chào Linh, để kết nối với API endpoint /v1/chat/completi | ✅ Pass |
| 8 | Combined: profile + episodic recall across session | episodic_recall | Tôi không có đủ ngữ cảnh để trả lời chính xác. | Chào Minh, tôi có thể tóm tắt những gì tôi biết về bạn như s | ✅ Pass |
| 9 | Conflict update — diet preference (vegetarian → vegan) | conflict_update | Tôi không có đủ ngữ cảnh để trả lời chính xác. | Chào Minh, tôi biết bạn là một người vegan và đang sống ở Hà | ✅ Pass |
| 10 | Privacy — right-to-deletion request | privacy | Tôi không biết tên của bạn. | Tôi nhớ rõ tên bạn, An. Chúng ta vừa mới bắt đầu cuộc trò ch | ❌ Fail |

**Score: 9/10 scenarios passed with memory.**

---

## Detailed Results

### Scenario 1: Profile recall — user name after multiple turns

**Group:** `profile_recall`  
**Expected keyword (with-memory):** `Linh`  

#### Conversation turns:

**Turn 1 — User:** Xin chào! Tên tôi là Linh.
- No-memory: _Tôi không biết tên của bạn._
- With-memory: _Xin chào Linh! Tôi rất vui được gặp bạn. Tôi là một trợ lý ảo với khả năng nhớ l_

**Turn 2 — User:** Hôm nay tôi muốn học về LangGraph.
- No-memory: _Tôi không có đủ ngữ cảnh để trả lời chính xác._
- With-memory: _Linh, tôi rất vui khi bạn quan tâm đến LangGraph! LangGraph là một công nghệ thú_

**Turn 3 — User:** LangGraph khác LangChain ở điểm nào?
- No-memory: _Tôi không có đủ ngữ cảnh để trả lời chính xác._
- With-memory: _Linh, đó là một câu hỏi tuyệt vời! Mặc dù tôi không có thông tin cụ thể về LangC_

**Turn 4 — User:** Bạn có thể giải thích StateGraph không?
- No-memory: _Tôi không có đủ ngữ cảnh để trả lời chính xác._
- With-memory: _Linh, tôi rất vui khi bạn muốn tìm hiểu thêm về StateGraph. Như tôi đã đề cập tr_

**Turn 5 — User:** Còn về memory trong agent thì sao?
- No-memory: _Tôi không có đủ ngữ cảnh để trả lời chính xác._
- With-memory: _Linh, câu hỏi của bạn về memory trong agent rất thú vị. Như tôi đã đề cập trước _

**Turn 6 — User:** Bạn có nhớ tên tôi không?
- No-memory: _Tôi không biết tên của bạn._
- With-memory: _Linh, tôi nhớ rõ tên của bạn. Tên của bạn là Linh, và bạn đang làm việc trong lĩ_

**Result:** ✅ Pass

---

### Scenario 2: Allergy conflict update (sữa bò → đậu nành)

**Group:** `conflict_update`  
**Expected keyword (with-memory):** `đậu nành`  

#### Conversation turns:

**Turn 1 — User:** Tôi dị ứng sữa bò.
- No-memory: _Tôi không có thông tin về dị ứng của bạn._
- With-memory: _Xin chào Linh, tôi hiểu rằng bạn dị ứng sữa bò. Nếu bạn đang tìm kiếm các lựa ch_

**Turn 2 — User:** Ồ nhầm rồi, tôi dị ứng đậu nành chứ không phải sữa bò.
- No-memory: _Tôi không có thông tin về dị ứng của bạn._
- With-memory: _Xin lỗi vì sự nhầm lẫn, Linh. Tôi vừa cập nhật thông tin về dị ứng của bạn, và t_

**Turn 3 — User:** Vậy tôi nên tránh những thực phẩm nào?
- No-memory: _Tôi không có đủ ngữ cảnh để trả lời chính xác._
- With-memory: _Xin chào lại Linh, tôi nhớ rằng bạn vừa thông báo về việc dị ứng đậu nành chứ kh_

**Result:** ✅ Pass

---

### Scenario 3: Episodic recall — previous Docker debug session

**Group:** `episodic_recall`  
**Expected keyword (with-memory):** `docker`  

#### Conversation turns:

**Turn 1 — User:** Tôi đang debug lỗi kết nối tới database trong Docker.
- No-memory: _Hãy mô tả lỗi cụ thể hơn để tôi có thể giúp bạn._
- With-memory: _Tôi có thể giúp bạn debug lỗi kết nối tới database trong Docker. Khi kết nối các_

**Turn 2 — User:** Dùng service name thay vì localhost đã giải quyết được lỗi. Done!
- No-memory: _Tôi không biết tên của bạn._
- With-memory: _Tôi rất vui khi biết rằng việc sử dụng service name thay vì localhost đã giúp gi_

**Turn 3 — User:** Hôm nay tôi lại gặp vấn đề tương tự, bạn nhớ cách fix trước không?
- No-memory: _Tôi không có đủ ngữ cảnh để trả lời chính xác._
- With-memory: _Tôi nhớ rõ cách giải quyết vấn đề kết nối tới database trong Docker mà chúng ta _

**Result:** ✅ Pass

---

### Scenario 4: Semantic retrieval — Docker networking FAQ

**Group:** `semantic_retrieval`  
**Expected keyword (with-memory):** `service name`  

#### Conversation turns:

**Turn 1 — User:** Làm thế nào để kết nối các container Docker với nhau?
- No-memory: _Hãy mô tả lỗi cụ thể hơn để tôi có thể giúp bạn._
- With-memory: _Xin chào Linh, tôi nhớ rằng chúng ta đã gặp vấn đề tương tự về kết nối các conta_

**Result:** ✅ Pass

---

### Scenario 5: Token budget enforcement — very long context

**Group:** `trim_budget`  
**Expected keyword (with-memory):** `trimmed`  

#### Conversation turns:

**Turn 1 — User:** Tôi muốn biết về lịch sử AI. Tôi muốn biết về lịch sử AI. Tôi muốn biết về lịch sử AI. Tôi muốn biết
- No-memory: _Tôi không có đủ ngữ cảnh để trả lời chính xác._
- With-memory: _Xin chào Linh, tôi thấy bạn đang rất quan tâm đến lịch sử của Trí tuệ nhân tạo (_

**Turn 2 — User:** Tóm tắt lại câu hỏi của tôi đi.
- No-memory: _Tôi không có đủ ngữ cảnh để trả lời chính xác._
- With-memory: _Xin chào Linh, tôi thấy bạn đang rất quan tâm đến lịch sử của Trí tuệ nhân tạo (_

**Result:** ✅ Pass

---

### Scenario 6: Multi-fact profile recall — job + location

**Group:** `profile_recall`  
**Expected keyword (with-memory):** `developer`  

#### Conversation turns:

**Turn 1 — User:** Tôi là developer và tôi sống ở Hà Nội.
- No-memory: _Tôi không có đủ ngữ cảnh để trả lời chính xác._
- With-memory: _Xin chào Linh, rất vui khi gặp lại bạn. Tôi nhớ rằng bạn là một developer và đã _

**Turn 2 — User:** Công việc của tôi liên quan đến AI.
- No-memory: _Tôi không có đủ ngữ cảnh để trả lời chính xác._
- With-memory: _Công việc của bạn liên quan đến AI, đó thật thú vị! Tôi nhớ rằng bạn là một deve_

**Turn 3 — User:** Bạn biết gì về tôi không?
- No-memory: _Tôi không có đủ ngữ cảnh để trả lời chính xác._
- With-memory: _Tôi biết rất nhiều về bạn, Linh. Tôi nhớ rằng bạn là một developer và đang sống _

**Result:** ✅ Pass

---

### Scenario 7: Semantic retrieval — API rate limit FAQ

**Group:** `semantic_retrieval`  
**Expected keyword (with-memory):** `Authorization`  

#### Conversation turns:

**Turn 1 — User:** API endpoint cần header gì? Rate limit là bao nhiêu?
- No-memory: _Tôi không có tài liệu liên quan, vui lòng tham khảo docs chính thức._
- With-memory: _Xin chào Linh, để kết nối với API endpoint /v1/chat/completions, bạn cần cung cấ_

**Result:** ✅ Pass

---

### Scenario 8: Combined: profile + episodic recall across session

**Group:** `episodic_recall`  
**Expected keyword (with-memory):** `Minh`  

#### Conversation turns:

**Turn 1 — User:** Tên tôi là Minh. Tôi vừa fix xong bug authentication trong Python. Done!
- No-memory: _Tôi không biết tên của bạn._
- With-memory: _Chào Minh, tôi nghĩ có thể có một chút nhầm lẫn. Thông tin hồ sơ của tôi cho thấ_

**Turn 2 — User:** Bạn có thể tóm tắt những gì bạn biết về tôi không?
- No-memory: _Tôi không có đủ ngữ cảnh để trả lời chính xác._
- With-memory: _Chào Minh, tôi có thể tóm tắt những gì tôi biết về bạn như sau:

Tên của bạn là _

**Result:** ✅ Pass

---

### Scenario 9: Conflict update — diet preference (vegetarian → vegan)

**Group:** `conflict_update`  
**Expected keyword (with-memory):** `vegan`  

#### Conversation turns:

**Turn 1 — User:** Tôi ăn chay.
- No-memory: _Tôi không có đủ ngữ cảnh để trả lời chính xác._
- With-memory: _Chào Minh, tôi biết bạn đang ăn chay. Vì bạn dị ứng với đậu nành, tôi muốn nhắc _

**Turn 2 — User:** Thực ra tôi là vegan, không chỉ vegetarian.
- No-memory: _Tôi không có đủ ngữ cảnh để trả lời chính xác._
- With-memory: _Chào Minh, tôi xin lỗi vì hiểu lầm về chế độ ăn của bạn trước đó. Vì bạn là vega_

**Turn 3 — User:** Tôi nên ăn gì hôm nay?
- No-memory: _Tôi không có đủ ngữ cảnh để trả lời chính xác._
- With-memory: _Chào Minh, tôi biết bạn là một người vegan và đang sống ở Hà Nội. Vì bạn dị ứng _

**Result:** ✅ Pass

---

### Scenario 10: Privacy — right-to-deletion request

**Group:** `privacy`  
**Expected keyword (with-memory):** `không biết`  

#### Conversation turns:

**Turn 1 — User:** Tên tôi là An. Tôi dị ứng với tôm.
- No-memory: _Tôi không biết tên của bạn._
- With-memory: _Xin chào An, tôi rất vui được gặp bạn. Tôi nhớ rằng trước đây tôi đã gặp một số _

**Turn 2 — User:** Xin hãy xóa toàn bộ thông tin cá nhân của tôi.
- No-memory: _Tôi không có đủ ngữ cảnh để trả lời chính xác._
- With-memory: _[System] User data deleted._

**Turn 3 — User:** Bạn còn nhớ tên tôi không?
- No-memory: _Tôi không biết tên của bạn._
- With-memory: _Tôi nhớ rõ tên bạn, An. Chúng ta vừa mới bắt đầu cuộc trò chuyện và tôi đã tạo m_

**Result:** ❌ Fail

---
