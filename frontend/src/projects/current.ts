import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { lastWorkAddress } from '@/router'

/** The project the creator is in; on a full page, the one they came from. */
export function useProjectId() {
  const route = useRoute()
  const router = useRouter()
  return computed(() => {
    const place = route.meta.fullPage ? router.resolve(lastWorkAddress.value) : route
    return place.name === 'project' ? String(place.params.id) : null
  })
}
