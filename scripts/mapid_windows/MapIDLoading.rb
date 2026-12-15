# Keep the window informative during the pure Ruby integrity checks.
module MapIDLoading
  STEPS = ["Iniciando o jogo", "Lendo os dados", "Preparando os mapas",
           "Verificando Alola e Galar", "Verificando Unova", "Verificando Hoenn",
           "Carregando as regras regionais"].freeze

  def self.show(step)
    w,h = Graphics.width,Graphics.height
    unless @panel
      @panel = Sprite.new
      @panel.bitmap = Bitmap.new(w,h)
      @panel.z = 9999
    end
    b = @panel.bitmap
    b.fill_rect(0,0,w,h,Color.new(12,27,49))
    b.gradient_fill_rect(0,0,w,h,Color.new(18,55,93),Color.new(9,20,41),true) if b.respond_to?(:gradient_fill_rect)
    b.font.name = "Arial"
    b.font.bold = true
    b.font.size = 26
    b.font.color = Color.new(238,248,255)
    b.draw_text(0,h/2-74,w,38,"MAPID",1)
    b.font.size = 18
    b.font.bold = false
    b.font.color = Color.new(177,224,249)
    b.draw_text(0,h/2-33,w,32,"Pokémon Blue · Desastre Paradoxal",1)
    x = (w-280)/2
    STEPS.size.times do |i|
      color = i<=step ? Color.new(255,208,77) : Color.new(54,85,113)
      b.fill_rect(x+40*i,h/2+18,36,5,color)
    end
    b.font.size = 16
    b.font.color = Color.new(228,241,250)
    b.draw_text(0,h/2+38,w,30,STEPS.fetch(step)+"…",1)
    Graphics.transition(0) if step.zero?
    Graphics.update
  end

  def self.close
    return unless @panel
    @panel.bitmap.dispose
    @panel.dispose
    @panel = nil
  end
end
