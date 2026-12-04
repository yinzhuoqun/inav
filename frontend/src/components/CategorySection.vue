<template>
  <section :id="`category-${category.id}`" class="category-section">
    <header class="section-head">
      <CategoryIcon :icon="category.icon" :size="30" />
      <div class="section-title">
        <div class="title-line">
          <h2>{{ category.name }}</h2>
          <span class="count-chip">{{ category.link_count }} 个书签</span>
          <span v-if="category.is_private" class="private-chip">
            <i class="fa-solid fa-lock" /> 私密
          </span>
          <p v-if="category.description">{{ category.description }}</p>
        </div>
      </div>
      <a class="section-link" href="#top" @click.prevent="$emit('backTop')">
        <i class="fa-solid fa-arrow-up" />
      </a>
    </header>

    <div v-if="category.links?.length" class="card-grid">
      <SiteCard
        v-for="link in category.links"
        :key="link.id"
        :link="link"
        @open="$emit('open', $event)"
      />
    </div>

    <div
      v-for="child in visibleChildren"
      :id="`category-${child.id}`"
      :key="child.id"
      class="sub-block"
    >
      <div class="sub-head">
        <CategoryIcon :icon="child.icon" :size="26" />
        <h3>{{ child.name }}</h3>
        <span class="sub-count">{{ child.link_count }}</span>
        <span v-if="child.description" class="sub-desc">{{ child.description }}</span>
      </div>
      <div v-if="child.links?.length" class="card-grid">
        <SiteCard
          v-for="link in child.links"
          :key="link.id"
          :link="link"
          @open="$emit('open', $event)"
        />
      </div>
      <p v-else class="sub-empty">这个子分类还没有书签</p>
    </div>

    <div v-if="!category.links?.length && !visibleChildren.length" class="section-empty">
      <i class="fa-regular fa-folder-open" />
      <span>这个分类还没有书签，去后台添加一个吧</span>
    </div>
  </section>
</template>

<script setup>
import { computed } from 'vue'
import CategoryIcon from './CategoryIcon.vue'
import SiteCard from './SiteCard.vue'

const props = defineProps({
  category: { type: Object, required: true },
})

defineEmits(['open', 'backTop'])

const visibleChildren = computed(() =>
  (props.category.children || []).filter(
    (child) => child.link_count > 0 || child.links?.length || child.children?.length
  )
)
</script>

<style scoped>
.category-section {
  background: rgba(255, 255, 255, 0.92);
  border: 1px solid rgba(226, 232, 240, 0.9);
  border-radius: 20px;
  padding: 16px 20px 14px;
  box-shadow: 0 6px 24px rgba(15, 23, 42, 0.035);
  scroll-margin-top: 16px;
}
.section-head {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 10px;
}
.section-title {
  flex: 1;
  min-width: 0;
}
.title-line {
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 0;
}
h2 {
  margin: 0;
  font-size: 16px;
  font-weight: 700;
  letter-spacing: -0.2px;
  color: #0f172a;
  white-space: nowrap;
}
.count-chip {
  font-size: 10px;
  color: #94a3b8;
  background: #f1f5f9;
  padding: 2px 8px;
  border-radius: 99px;
  font-weight: 500;
  flex: none;
}
.private-chip {
  font-size: 10px;
  color: #b45309;
  background: #fef3c7;
  padding: 2px 7px;
  border-radius: 99px;
  display: inline-flex;
  align-items: center;
  gap: 3px;
  flex: none;
}
.section-title p {
  margin: 0 0 0 2px;
  font-size: 11.5px;
  color: #a3aebd;
  flex: 1 1 0;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.section-link {
  width: 28px;
  height: 28px;
  border-radius: 8px;
  display: grid;
  place-items: center;
  color: #b6c2d1;
  background: #f8fafc;
  font-size: 10px;
  transition: all 0.18s ease;
  flex: none;
}
.section-link:hover {
  color: var(--accent);
  background: var(--accent-soft);
}
.card-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(190px, 1fr));
  gap: 10px;
}
.sub-block {
  margin-top: 14px;
  padding-top: 12px;
  border-top: 1px dashed #e8eef6;
  scroll-margin-top: 16px;
}
.sub-head {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
}
.sub-head h3 {
  margin: 0;
  font-size: 14px;
  font-weight: 650;
  color: #334155;
}
.sub-count {
  font-size: 10px;
  color: #94a3b8;
  background: #f1f5f9;
  border-radius: 99px;
  padding: 1px 7px;
}
.sub-desc {
  font-size: 11px;
  color: #a3aebd;
  margin-left: 2px;
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
}
.sub-empty {
  margin: 0;
  padding: 10px 0;
  font-size: 12px;
  color: #b6c2d1;
}
.section-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 7px;
  padding: 26px 0 20px;
  color: #b6c2d1;
  font-size: 12px;
  border: 1px dashed #e2e8f0;
  border-radius: 13px;
}
.section-empty i {
  font-size: 20px;
}
@media (max-width: 720px) {
  .category-section {
    padding: 14px 14px 12px;
    border-radius: 17px;
  }
  .card-grid {
    grid-template-columns: repeat(auto-fill, minmax(150px, 1fr));
    gap: 8px;
  }
  .section-title p {
    display: none;
  }
  .section-link {
    display: none;
  }
}
</style>
