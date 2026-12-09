import { useGLTF } from '@react-three/drei'
import { useFrame } from '@react-three/fiber'
import type { ThreeEvent } from '@react-three/fiber'
import { useEffect, useLayoutEffect, useMemo } from 'react'
import type { RefObject } from 'react'
import * as THREE from 'three'

// GLB'deki her parça düğümünün extras.patlat vektörü (metre) FreeCAD betiğinde hesaplanır.
// Patlatma oranı (0..1) bir ref'ten her karede okunur; React yeniden çizimi olmaz.

export interface Parca {
  id: string
  obj: THREE.Object3D
  taban: THREE.Vector3
  vektor: THREE.Vector3
  no: number
  ad: string
}

export interface ModelProps {
  url: string
  oran: RefObject<number>
  /** Tüm modeli bu vektör kadar patlatır (KiCad kartı gibi extras'sız modeller için, metre). */
  grupPatlat?: [number, number, number]
  konum?: [number, number, number]
  /** Vurgulanan parça kimlikleri; boş değilse diğerleri saydamlaşır. */
  secili?: string[] | null
  uzerinde?: string[] | null
  onUzerinde?: (id: string | null) => void
  onSec?: (id: string | null) => void
  onHazir?: (parcalar: Parca[], kok: THREE.Object3D) => void
  /** Patlatma geçişinin yumuşaklığı (1/s). */
  hiz?: number
}

const VURGU = new THREE.Color('#C6F135')

function parcaBul(o: THREE.Object3D | null, harita: Map<THREE.Object3D, Parca>): Parca | null {
  while (o) {
    const p = harita.get(o)
    if (p) return p
    o = o.parent
  }
  return null
}

export function Model({ url, oran, grupPatlat, konum, secili, uzerinde, onUzerinde, onSec, onHazir, hiz = 7 }: ModelProps) {
  const { scene } = useGLTF(url)
  const { kok, parcalar, harita } = useMemo(() => {
    const kok = scene.clone(true)
    const parcalar: Parca[] = []
    const harita = new Map<THREE.Object3D, Parca>()
    kok.traverse((o) => {
      const m = o as THREE.Mesh
      if (m.isMesh) {
        const mats = (Array.isArray(m.material) ? m.material : [m.material]).map((x) => {
          const c = (x as THREE.MeshStandardMaterial).clone()
          c.userData.opak = c.opacity
          return c
        })
        m.material = Array.isArray(m.material) ? mats : mats[0]
      }
      const p = o.userData?.patlat as number[] | undefined
      if (p) {
        const parca: Parca = {
          id: o.name, obj: o, taban: o.position.clone(), vektor: new THREE.Vector3(p[0], p[1], p[2]),
          no: Number(o.userData.no ?? 0), ad: String(o.userData.ad ?? o.name),
        }
        parcalar.push(parca)
        harita.set(o, parca)
      }
    })
    return { kok, parcalar, harita }
  }, [scene])

  useLayoutEffect(() => { onHazir?.(parcalar, kok) }, [parcalar, kok, onHazir])
  // klonlanan malzemeler bileşen sökülünce serbest bırakılır (geometri useGLTF önbelleğiyle paylaşılır, dokunulmaz)
  useEffect(() => () => {
    kok.traverse((o) => {
      const m = o as THREE.Mesh
      if (m.isMesh) (Array.isArray(m.material) ? m.material : [m.material]).forEach((x) => x.dispose())
    })
  }, [kok])

  // vurgu ve odak: seçili parça dışındakiler saydamlaşır
  useLayoutEffect(() => {
    kok.traverse((o) => {
      const m = o as THREE.Mesh
      if (!m.isMesh) return
      const p = parcaBul(m, harita)
      const mats = (Array.isArray(m.material) ? m.material : [m.material]) as THREE.MeshStandardMaterial[]
      for (const mat of mats) {
        const sec = !!(p && secili?.includes(p.id))
        const aktif = sec || !!(p && uzerinde?.includes(p.id))
        mat.emissive = aktif ? VURGU : new THREE.Color(0)
        mat.emissiveIntensity = aktif ? (sec ? 0.22 : 0.12) : 0
        const sonuk = !!secili?.length && !sec
        mat.transparent = !!sonuk
        mat.opacity = sonuk ? 0.16 : (mat.userData.opak ?? 1)
        mat.depthWrite = !sonuk
        mat.needsUpdate = true
      }
    })
  }, [kok, harita, secili, uzerinde])

  const goster = useMemo(() => ({ v: 0 }), [])
  useFrame((_, dt) => {
    const hedef = oran.current ?? 0
    goster.v += (hedef - goster.v) * (1 - Math.exp(-dt * hiz))
    if (Math.abs(hedef - goster.v) < 1e-4) goster.v = hedef
    for (const p of parcalar) p.obj.position.copy(p.taban).addScaledVector(p.vektor, goster.v)
    if (grupPatlat) kok.position.set(grupPatlat[0] * goster.v, grupPatlat[1] * goster.v, grupPatlat[2] * goster.v)
  })

  const ev = (f?: (id: string | null) => void) => (e: ThreeEvent<PointerEvent>) => {
    if (!f) return
    e.stopPropagation()
    f(parcaBul(e.object, harita)?.id ?? null)
  }

  return (
    <group position={konum}>
      <primitive
        object={kok}
        onPointerOver={ev(onUzerinde)}
        onPointerOut={onUzerinde ? (e: ThreeEvent<PointerEvent>) => { e.stopPropagation(); onUzerinde(null) } : undefined}
        onClick={onSec ? (e: ThreeEvent<MouseEvent>) => {
          if (e.delta > 5) return // sürükleyerek döndürme tıklama sayılmaz
          e.stopPropagation()
          onSec(parcaBul(e.object, harita)?.id ?? null)
        } : undefined}
      />
    </group>
  )
}
