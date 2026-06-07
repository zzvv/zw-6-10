<template>
  <div>
    <h2>我的订单</h2>
    <el-table :data="orders" border>
      <el-table-column prop="order_no" label="订单号" width="180" />
      <el-table-column prop="service_name" label="服务" />
      <el-table-column prop="address" label="地址" />
      <el-table-column prop="service_date" label="服务时间" width="160" />
      <el-table-column prop="status" label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="statusType(row.status)">{{ statusLabel(row.status) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="total_amount" label="金额" width="100" />
      <el-table-column label="操作" width="200">
        <template #default="{ row }">
          <el-button size="small" @click="viewDetail(row)">详情</el-button>
          <el-button v-if="row.status === 'completed' && !row.rating" size="small" type="primary" @click="openReview(row)">评价</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogVisible" title="评价" width="400px">
      <el-form :model="reviewForm">
        <el-form-item label="评分">
          <el-rate v-model="reviewForm.rating" />
        </el-form-item>
        <el-form-item label="评价">
          <el-input v-model="reviewForm.review" type="textarea" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitReview">提交</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="detailVisible" title="订单详情" width="800px">
      <el-descriptions v-if="detail" :column="2" border>
        <el-descriptions-item label="订单号">{{ detail.order_no }}</el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag :type="statusType(detail.status)">{{ statusLabel(detail.status) }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="服务">{{ detail.service_name }}</el-descriptions-item>
        <el-descriptions-item label="服务时间">{{ detail.service_date }}</el-descriptions-item>
        <el-descriptions-item label="家政人员" v-if="detail.worker_name">{{ detail.worker_name }}</el-descriptions-item>
        <el-descriptions-item label="地址">{{ detail.address }}</el-descriptions-item>
        <el-descriptions-item label="联系人">{{ detail.contact_name }} ({{ detail.contact_phone }})</el-descriptions-item>
        <el-descriptions-item label="金额" v-if="detail.total_amount">¥{{ detail.total_amount }}</el-descriptions-item>
        <el-descriptions-item label="备注" v-if="detail.remark">{{ detail.remark }}</el-descriptions-item>
        <el-descriptions-item label="我的评分" v-if="detail.rating">
          <el-rate :model-value="detail.rating" disabled />
        </el-descriptions-item>
        <el-descriptions-item label="我的评价" v-if="detail.review">{{ detail.review }}</el-descriptions-item>
      </el-descriptions>

      <el-divider>服务对比照片</el-divider>
      <div class="compare-section">
        <div class="compare-col">
          <h4 style="margin: 0 0 10px 0; color: #409eff;">服务前</h4>
          <div class="photo-list">
            <div v-for="p in detail?.before_photos || []" :key="p.id" class="photo-item">
              <el-image :src="'/' + p.file_path" :preview-src-list="getAllPreviewUrls()" :initial-index="getPreviewIndex(p, 'before')" fit="cover" class="photo-img" />
              <div v-if="p.description" class="photo-desc">{{ p.description }}</div>
              <div class="photo-time">{{ formatTime(p.created_at) }}</div>
            </div>
            <div v-if="(detail?.before_photos || []).length === 0" class="empty-text">暂无服务前照片</div>
          </div>
        </div>
        <div class="compare-col">
          <h4 style="margin: 0 0 10px 0; color: #67c23a;">服务后</h4>
          <div class="photo-list">
            <div v-for="p in detail?.after_photos || []" :key="p.id" class="photo-item">
              <el-image :src="'/' + p.file_path" :preview-src-list="getAllPreviewUrls()" :initial-index="getPreviewIndex(p, 'after')" fit="cover" class="photo-img" />
              <div v-if="p.description" class="photo-desc">{{ p.description }}</div>
              <div class="photo-time">{{ formatTime(p.created_at) }}</div>
            </div>
            <div v-if="(detail?.after_photos || []).length === 0" class="empty-text">暂无服务后照片</div>
          </div>
        </div>
      </div>

      <template #footer>
        <el-button @click="detailVisible = false">关闭</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import request from '../../api/request'
import { ElMessage } from 'element-plus'

const orders = ref([])
const dialogVisible = ref(false)
const detailVisible = ref(false)
const currentOrder = ref(null)
const detail = ref(null)
const reviewForm = ref({ rating: 5, review: '' })

onMounted(async () => {
  orders.value = await request.get('/orders/my')
})

function statusType(s) {
  const map = { pending: 'warning', assigned: 'info', accepted: 'primary', in_service: '', completed: 'success', cancelled: 'danger' }
  return map[s] || 'info'
}
function statusLabel(s) {
  const map = { pending: '待分配', assigned: '已分配', accepted: '已接受', in_service: '服务中', completed: '已完成', cancelled: '已取消' }
  return map[s] || s
}
function formatTime(t) {
  return t ? t.replace('T', ' ').slice(0, 16) : ''
}

function openReview(row) {
  currentOrder.value = row
  reviewForm.value = { rating: 5, review: '' }
  dialogVisible.value = true
}

async function submitReview() {
  await request.post('/orders/' + currentOrder.value.id + '/review', reviewForm.value)
  ElMessage.success('评价成功')
  dialogVisible.value = false
  orders.value = await request.get('/orders/my')
}

async function viewDetail(row) {
  detail.value = await request.get('/orders/' + row.id + '/detail')
  detailVisible.value = true
}

function getAllPreviewUrls() {
  const before = (detail.value?.before_photos || []).map(p => '/' + p.file_path)
  const after = (detail.value?.after_photos || []).map(p => '/' + p.file_path)
  return [...before, ...after]
}

function getPreviewIndex(photo, type) {
  const before = detail.value?.before_photos || []
  if (type === 'before') {
    return before.findIndex(p => p.id === photo.id)
  } else {
    return before.length + (detail.value?.after_photos || []).findIndex(p => p.id === photo.id)
  }
}
</script>

<style scoped>
.compare-section {
  display: flex;
  gap: 24px;
}
.compare-col {
  flex: 1;
  min-width: 0;
}
.photo-list {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
}
.photo-item {
  width: 140px;
  text-align: center;
}
.photo-img {
  width: 140px;
  height: 140px;
  border-radius: 4px;
  border: 1px solid #eee;
}
.photo-desc {
  font-size: 12px;
  color: #666;
  margin-top: 4px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.photo-time {
  font-size: 11px;
  color: #999;
  margin-top: 2px;
}
.empty-text {
  color: #999;
  font-size: 13px;
  padding: 20px 0;
}
</style>
