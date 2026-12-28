import sharp from 'sharp'
import { existsSync } from 'node:fs'
let images = []
for (const [i, id] of [...'ABCDEF'].entries()) {
  const file = '../.work/' + id + '.png'
  if (!existsSync(file)) continue
  await sharp(file)
    .webp({ quality: 91 })
    .toFile('public/' + id + '.webp')
  images.push({
    input: await sharp(file)
      .resize(480)
      .flatten({
        background: [
          '#cdbba6',
          '#383a3f',
          '#164030',
          '#eeeeee',
          '#d23716',
          '#345270',
        ][i],
      })
      .png()
      .toBuffer(),
    left: (i % 2) * 480,
    top: Math.floor(i / 2) * 275,
  })
}
await sharp({
  create: { width: 960, height: 825, channels: 3, background: '#222' },
})
  .composite(images)
  .png()
  .toFile('../.work/proof.png')
