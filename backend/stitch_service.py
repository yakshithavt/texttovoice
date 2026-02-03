def stitch_video(clips, steps):

    timeline = []

    for i, clip in enumerate(clips):

        timeline.append({
          "asset": clip,
          "text": steps[i]["narration"]
        })

    # send to Shotstack free tier
    final = shotstack_render(timeline)

    return final["url"]
