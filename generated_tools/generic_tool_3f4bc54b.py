def run(**kwargs):
    """Generate a simple melody and return note information"""
    import random
    
    # Get parameters from kwargs
    num_notes = kwargs.get('num_notes', 8)
    scale = kwargs.get('scale', 'C_major')
    tempo = kwargs.get('tempo', 120)
    
    try:
        # Define musical scales (note frequencies in Hz)
        scales = {
            'C_major': [261.63, 293.66, 329.63, 349.23, 392.00, 440.00, 493.88, 523.25],  # C D E F G A B C
            'A_minor': [220.00, 246.94, 261.63, 293.66, 329.63, 349.23, 392.00, 440.00],  # A B C D E F G A
            'G_major': [196.00, 220.00, 246.94, 261.63, 293.66, 329.63, 369.99, 392.00]   # G A B C D E F# G
        }
        
        # Get the selected scale
        selected_scale = scales.get(scale, scales['C_major'])
        
        # Generate melody notes
        melody = []
        note_names = ['C', 'D', 'E', 'F', 'G', 'A', 'B', 'C']
        
        for i in range(num_notes):
            note_index = random.randint(0, len(selected_scale) - 1)
            frequency = selected_scale[note_index]
            duration = random.choice([0.25, 0.5, 1.0])  # quarter, half, whole note
            
            melody.append({
                'note': note_names[note_index % len(note_names)],
                'frequency': frequency,
                'duration': duration,
                'position': i
            })
        
        # Calculate total duration
        total_duration = sum(note['duration'] for note in melody)
        
        return {
            "status": "success",
            "result": "melody generated",
            "melody": melody,
            "num_notes": len(melody),
            "scale": scale,
            "tempo": tempo,
            "total_duration": total_duration,
            "metadata": {
                "scale_frequencies": selected_scale,
                "available_scales": list(scales.keys())
            }
        }
        
    except Exception as e:
        return {
            "status": "error",
            "reason": str(e)
        }