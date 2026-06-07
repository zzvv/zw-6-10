<template>
  <div>
    <h2>我的任务</h2>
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
      <el-table-column label="操作" width="280">
        <template #default="{ row }">
          <el-button size="small" @click="viewDetail(row)">详情</el-button>
          <el-button v-if="row.status === 'assigned'" size="small" type="primary" @click="action(row, 'accept')">接受</el-button>
          <el-button v-if="row.status === 'accepted'" size="small" type="primary" @click="action(row, 'start')">开始服务</el-button>
          <el-button v-if="row.status === 'in_service'" size="small" type="success" @click="action(row, 'complete')">完成</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="detailVisible" title="订单详情" width="800px">
      <el-descriptions v-if="detail" :column="2" border>
        <el-descriptions-item label="订单号">{{ detail.order_no }}</el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag :type="statusType(detail.status)">{{ statusLabel(detail.status) }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="服务">{{ detail.service_name }}</el-descriptions-item>
        <el-descriptions-item label="服务时间">{{ detail.service_date }}</el-descriptions-item>
        <el-descriptions-item label="地址">{{ detail.address }}</el-descriptions-item>
        <el-descriptions-item label="联系人">{{ detail.contact_name }} ({{ detail.contact_phone }})</el-descriptions-item>
        <el-descriptions-item label="金额" v-if="detail.total_amount">¥{{ detail.total_amount }}</el-descriptions-item>
        <el-descriptions-item label="备注" v-if="detail.remark">{{ detail.remark }}</el-descriptions-item>
      </el-descriptions>

      <el-divider>服务前照片</el-divider>
      <div class="photo-section">
        <el-upload
          v-if="['accepted', 'in_service'].includes(detail?.status)"
          :show-file-list="false"
          :before-upload="(f) => beforeUpload(f, 'before')"
          :http-request="(o) => uploadPhoto(o, 'before')"
          accept="image/*"
          class="upload-btn"
        >
          <el-button type="primary">上传服务前照片</el-button>
        </el-upload>
        <div class="photo-list">
          <div v-for="p in detail?.before_photos || []" :key="p.id" class="photo-item">
            <el-image :src="'/' + p.file_path" :preview-src-list="['/' + p.file_path]" fit="cover" class="photo-img" />
            <div v-if="p.description" class="photo-desc">{{ p.description }}</div>
            <div class="photo-time">{{ formatTime(p.created_at) }}</div>
          </div>
          <div v-if="(detail?.before_photos || []).length === 0" class="empty-text">暂无服务前照片</div>
        </div>
      </div>

      <el-divider>服务后照片</el-divider>
      <div class="photo-section">
        <el-upload
          v-if="['in_service', 'completed'].includes(detail?.status)"
          :show-file-list="false"
          :before-upload="(f) => beforeUpload(f, 'after')"
          :http-request="(o) => uploadPhoto(o, 'after')"
          accept="image/*"
          class="upload-btn"
        >
          <el-button type="success">上传服务后照片</el-button>
        </el-upload>
        <div class="photo-list">
          <div v-for="p in detail?.after_photos || []" :key="p.id" class="photo-item">
            <el-image :src="'/' + p.file_path" :preview-src-list="['/' + p.file_path]" fit="cover" class="photo-img" />
            <div v-if="p.description" class="photo-desc">{{ p.description }}</div>
            <div class="photo-time">{{ formatTime(p.created_at) }}</div>
          </div>
          <div v-if="(detail?.after_photos || []).length === 0" class="empty-text">暂无服务后照片</div>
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
import { ElMessage, ElMessageBox } from 'element-plus'

const orders = ref([])
const detailVisible = ref(false)
const detail = ref(null)

onMounted(async () => {
  orders.value = await request.get('/worker/orders')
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

async function action(row, type) {
  await request.post('/worker/orders/' + row.id + '/' + type)
  ElMessage.success('操作成功')
  orders.value = await request.get('/worker/orders')
}

async function viewDetail(row) {
  detail.value = await request.get('/orders/' + row.id + '/detail')
  detailVisible.value = true
}

function beforeUpload(file, type) {
  const isImage = file.type.startsWith('image/')
  const isLt10M = file.size / 1024 / 1024 < 10
  if (!isImage) {
    ElMessage.error('只能上传图片文件!')
    return false
  }
  if (!isLt10M) {
    ElMessage.error('图片大小不能超过 10MB!')
    return false
  }
  return true
}

async function uploadPhoto(options, photoType) {
  try {
    const { value: description } = await ElMessageBox.prompt(
      '请输入照片描述（可选）',
      photoType === 'before' ? '上传服务前照片' : '上传服务后照片',
      { confirmButtonText: '确定', cancelButtonText: '取消', inputPattern: /.*/, inputErrorMessage: '', inputValue: '' }
    ).catch(() => null)
    const formData = new FormData()
    formData.append('photo_type', photoType)
    if (description !== undefined) formData.append('description', description)
    formData.append('file', options.file)
    await request.post('/worker/orders/' + detail.value.id + '/photos', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
    ElMessage.success('上传成功')
    detail.value = await request.get('/orders/' + detail.value.id + '/detail')
  } catch (e) {
    if (e !== 'cancel') console.error(e)
  }
}
</script>

<style scoped>
.photo-section {
  margin-bottom: 16px;
}
.upload-btn {
  margin-bottom: 12px;
}
.photo-list {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
}
.photo-item {
  width: 150px;
  text-align: center;
}
.photo-img {
  width: 150px;
  height: 150px;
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
