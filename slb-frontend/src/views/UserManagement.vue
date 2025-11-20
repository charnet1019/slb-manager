<template>
  <div class="user-management">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>用户管理</span>
          <el-button type="primary" @click="showAddUserDialog">添加用户</el-button>
        </div>
      </template>
      
      <el-table :data="users" style="width: 100%">
        <el-table-column prop="username" label="用户名" width="200" />
        <el-table-column prop="is_admin" label="角色" width="150">
          <template #default="scope">
            <el-tag :type="scope.row.is_admin ? 'danger' : 'primary'">
              {{ scope.row.is_admin ? '管理员' : '普通用户' }}
            </el-tag>
            <el-tag v-if="isSuperAdmin(scope.row)" type="warning" size="small" style="margin-left: 5px;">
              超级
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间">
          <template #default="scope">
            {{ formatTime(scope.row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="250">
          <template #default="scope">
            <el-button
              v-if="!isSuperAdmin(scope.row)"
              size="small"
              @click="showEditUserDialog(scope.row)"
            >
              编辑
            </el-button>
            <el-button
              size="small"
              @click="showResetPasswordDialog(scope.row.username)"
            >
              修改密码
            </el-button>
            <el-button
              v-if="!isSuperAdmin(scope.row)"
              size="small"
              type="danger"
              @click="deleteUser(scope.row.username)"
            >
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
    
    <!-- 添加用户对话框 -->
    <el-dialog v-model="addUserDialogVisible" title="添加用户" width="500px">
      <el-form :model="newUser" :rules="addUserRules" ref="addUserFormRef" label-width="80px">
        <el-form-item label="用户名" prop="username">
          <el-input v-model="newUser.username" placeholder="请输入用户名" />
        </el-form-item>
        <el-form-item label="密码" prop="password">
          <el-input
            v-model="newUser.password"
            type="password"
            placeholder="请输入密码"
            show-password
          />
        </el-form-item>
        <el-form-item label="角色" prop="is_admin">
          <el-radio-group v-model="newUser.is_admin">
            <el-radio :label="false">普通用户</el-radio>
            <el-radio :label="true">管理员</el-radio>
          </el-radio-group>
        </el-form-item>
      </el-form>
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="addUserDialogVisible = false">取消</el-button>
          <el-button type="primary" @click="addUser">添加</el-button>
        </span>
      </template>
    </el-dialog>
    
    <!-- 编辑用户对话框 -->
    <el-dialog v-model="editUserDialogVisible" title="编辑用户" width="500px">
      <el-alert
        title="修改用户角色"
        :description="`正在修改用户 '${currentEditUsername}' 的角色`"
        type="info"
        :closable="false"
        style="margin-bottom: 20px;"
      />
      <el-form :model="editUserForm" label-width="80px">
        <el-form-item label="用户名">
          <el-input v-model="currentEditUsername" disabled />
        </el-form-item>
        <el-form-item label="角色">
          <el-radio-group v-model="editUserForm.is_admin">
            <el-radio :label="false">普通用户</el-radio>
            <el-radio :label="true">管理员</el-radio>
          </el-radio-group>
        </el-form-item>
      </el-form>
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="editUserDialogVisible = false">取消</el-button>
          <el-button type="primary" @click="updateUserRole">保存</el-button>
        </span>
      </template>
    </el-dialog>
    
    <!-- 重置密码对话框 -->
    <el-dialog v-model="resetPasswordDialogVisible" title="修改密码" width="500px">
      <el-alert
        title="管理员重置用户密码"
        :description="`正在为用户 '${currentEditUsername}' 重置密码`"
        type="info"
        :closable="false"
        style="margin-bottom: 20px;"
      />
      <el-form :model="resetPasswordForm" :rules="resetPasswordRules" ref="resetPasswordFormRef" label-width="100px">
        <el-form-item label="新密码" prop="newPassword">
          <el-input
            v-model="resetPasswordForm.newPassword"
            type="password"
            placeholder="请输入新密码"
            show-password
          />
        </el-form-item>
        <el-form-item label="确认新密码" prop="confirmPassword">
          <el-input
            v-model="resetPasswordForm.confirmPassword"
            type="password"
            placeholder="请再次输入新密码"
            show-password
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="resetPasswordDialogVisible = false">取消</el-button>
          <el-button type="primary" @click="resetPassword">确认</el-button>
        </span>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElCard, ElButton, ElTable, ElTableColumn, ElTag, ElDialog, ElForm, ElFormItem, ElInput, ElRadioGroup, ElRadio, ElMessageBox, ElMessage, ElAlert } from 'element-plus'
import { authAPI } from '../services/api'

const users = ref([])
const addUserDialogVisible = ref(false)
const editUserDialogVisible = ref(false)
const resetPasswordDialogVisible = ref(false)
const currentEditUsername = ref('')
const addUserFormRef = ref()
const resetPasswordFormRef = ref()

const newUser = reactive({
  username: '',
  password: '',
  is_admin: false
})

const editUserForm = reactive({
  is_admin: false
})

const resetPasswordForm = reactive({
  newPassword: '',
  confirmPassword: ''
})

const addUserRules = {
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    { min: 3, max: 50, message: '用户名长度在 3 到 50 个字符', trigger: 'blur' }
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, message: '密码长度不能少于 6 个字符', trigger: 'blur' }
  ]
}

const validateResetNewPassword = (rule: any, value: any, callback: any) => {
  if (value === '') {
    callback(new Error('请输入新密码'))
  } else if (value.length < 6) {
    callback(new Error('密码长度不能少于 6 个字符'))
  } else {
    if (resetPasswordForm.confirmPassword !== '') {
      resetPasswordFormRef.value?.validateField('confirmPassword')
    }
    callback()
  }
}

const validateResetConfirmPassword = (rule: any, value: any, callback: any) => {
  if (value === '') {
    callback(new Error('请再次输入新密码'))
  } else if (value !== resetPasswordForm.newPassword) {
    callback(new Error('两次输入的密码不一致'))
  } else {
    callback()
  }
}

const resetPasswordRules = {
  newPassword: [
    { required: true, validator: validateResetNewPassword, trigger: 'blur' }
  ],
  confirmPassword: [
    { required: true, validator: validateResetConfirmPassword, trigger: 'blur' }
  ]
}

const fetchUsers = async () => {
  try {
    const response = await authAPI.listUsers()
    users.value = response.data
  } catch (error: any) {
    console.error('Fetch users failed:', error)
    ElMessage.error(error.response?.data?.detail || '获取用户列表失败')
  }
}

const showAddUserDialog = () => {
  newUser.username = ''
  newUser.password = ''
  newUser.is_admin = false
  addUserDialogVisible.value = true
}

const addUser = async () => {
  if (!addUserFormRef.value) return
  
  await addUserFormRef.value.validate(async (valid: boolean) => {
    if (!valid) return
    
    try {
      await authAPI.createUser(newUser.username, newUser.password, newUser.is_admin)
      ElMessage.success('用户添加成功')
      addUserDialogVisible.value = false
      fetchUsers()
    } catch (error: any) {
      console.error('Add user failed:', error)
      ElMessage.error(error.response?.data?.detail || '添加用户失败')
    }
  })
}

const deleteUser = async (username: string) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除用户 "${username}" 吗？`,
      '确认删除',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning',
      }
    )
    
    await authAPI.deleteUser(username)
    ElMessage.success('用户删除成功')
    fetchUsers()
  } catch (error: any) {
    if (error !== 'cancel') {
      console.error('Delete user failed:', error)
      ElMessage.error(error.response?.data?.detail || '删除用户失败')
    }
  }
}

const showResetPasswordDialog = (username: string) => {
  currentEditUsername.value = username
  resetPasswordForm.newPassword = ''
  resetPasswordForm.confirmPassword = ''
  resetPasswordDialogVisible.value = true
}

const resetPassword = async () => {
  if (!resetPasswordFormRef.value) return
  
  await resetPasswordFormRef.value.validate(async (valid: boolean) => {
    if (!valid) return
    
    try {
      await authAPI.resetUserPassword(currentEditUsername.value, resetPasswordForm.newPassword)
      ElMessage.success(`用户 ${currentEditUsername.value} 的密码已重置`)
      resetPasswordDialogVisible.value = false
    } catch (error: any) {
      console.error('Reset password failed:', error)
      ElMessage.error(error.response?.data?.detail || '重置密码失败')
    }
  })
}

const showEditUserDialog = (user: any) => {
  currentEditUsername.value = user.username
  editUserForm.is_admin = user.is_admin
  editUserDialogVisible.value = true
}

const updateUserRole = async () => {
  try {
    await authAPI.updateUserRole(currentEditUsername.value, editUserForm.is_admin)
    ElMessage.success(`用户 ${currentEditUsername.value} 的角色已更新`)
    editUserDialogVisible.value = false
    fetchUsers()
  } catch (error: any) {
    console.error('Update user role failed:', error)
    ElMessage.error(error.response?.data?.detail || '修改用户角色失败')
  }
}

const formatTime = (timeStr: string) => {
  if (!timeStr) return ''
  const date = new Date(timeStr)
  return date.toLocaleString('zh-CN')
}

const isSuperAdmin = (user: any) => {
  return user.is_super_admin === true
}

onMounted(() => {
  fetchUsers()
})
</script>

<style scoped>
.user-management {
  padding: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.dialog-footer {
  text-align: right;
}
</style>
