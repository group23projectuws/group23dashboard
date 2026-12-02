import { createRouter, createWebHashHistory } from 'vue-router'
import { session } from './api'
import Login from './views/Login.vue'
import Dashboard from './views/Dashboard.vue'
import Projects from './views/Projects.vue'
import ProjectDetail from './views/ProjectDetail.vue'
import ImportData from './views/ImportData.vue'
import ProjectForm from './views/ProjectForm.vue'
import Users from './views/Users.vue'

const router = createRouter({
  history: createWebHashHistory(),
  routes: [
    { path: '/login', component: Login, meta: { public: true } },
    { path: '/', component: Dashboard },
    { path: '/projects', component: Projects },
    { path: '/projects/new', component: ProjectForm, meta: { admin: true } },
    { path: '/projects/:id/edit', component: ProjectForm, props: true, meta: { admin: true } },
    { path: '/projects/:id', component: ProjectDetail, props: true },
    { path: '/import', component: ImportData, meta: { admin: true } },
    { path: '/users', component: Users, meta: { admin: true } },
  ],
})

router.beforeEach((to) => {
  if (!to.meta.public && !session.token) return '/login'
  if (to.meta.admin && session.role !== 'admin') return '/'
})
export default router
