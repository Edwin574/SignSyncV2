/**
 * Avatar Controller for SignSync Extension
 * Simplified version for extension use
 */

class SignAvatar {
  constructor(canvasId, options = {}) {
    this.canvas = document.getElementById(canvasId);
    if (!this.canvas) {
      throw new Error(`Canvas element with id "${canvasId}" not found`);
    }
    
    this.ctx = this.canvas.getContext('2d');
    this.options = {
      width: options.width || 300,
      height: options.height || 450,
      backgroundColor: options.backgroundColor || 'transparent',
      ...options
    };
    
    this.canvas.width = this.options.width;
    this.canvas.height = this.options.height;
    
    // Animation state
    this.currentSign = null;
    this.animationFrame = 0;
    this.isAnimating = false;
    
    // Avatar parts
    this.avatarState = {
      head: { x: this.options.width / 2, y: 80, size: 50 },
      leftHand: { x: 120, y: 200, angle: 0 },
      rightHand: { x: 180, y: 200, angle: 0 },
      body: { x: this.options.width / 2, y: 280, width: 60, height: 150 }
    };
    
    // Sign database
    this.signDatabase = this.initializeSignDatabase();
    
    this.draw();
  }
  
  initializeSignDatabase() {
    return {
      'hello': {
        frames: 30,
        keyframes: [
          { frame: 0, leftHand: { x: 120, y: 200, angle: 0 }, rightHand: { x: 180, y: 200, angle: 0 } },
          { frame: 10, leftHand: { x: 140, y: 180, angle: -30 }, rightHand: { x: 160, y: 180, angle: 30 } },
          { frame: 20, leftHand: { x: 120, y: 200, angle: 0 }, rightHand: { x: 180, y: 200, angle: 0 } }
        ]
      },
      'thanks': {
        frames: 25,
        keyframes: [
          { frame: 0, leftHand: { x: 120, y: 200, angle: 0 }, rightHand: { x: 180, y: 200, angle: 0 } },
          { frame: 5, leftHand: { x: 110, y: 190, angle: -20 }, rightHand: { x: 190, y: 190, angle: 20 } },
          { frame: 15, leftHand: { x: 120, y: 200, angle: 0 }, rightHand: { x: 180, y: 200, angle: 0 } }
        ]
      },
      'yes': {
        frames: 20,
        keyframes: [
          { frame: 0, leftHand: { x: 120, y: 200, angle: 0 }, rightHand: { x: 180, y: 200, angle: 0 } },
          { frame: 10, leftHand: { x: 120, y: 180, angle: -45 }, rightHand: { x: 180, y: 180, angle: -45 } },
          { frame: 20, leftHand: { x: 120, y: 200, angle: 0 }, rightHand: { x: 180, y: 200, angle: 0 } }
        ]
      },
      'no': {
        frames: 20,
        keyframes: [
          { frame: 0, leftHand: { x: 120, y: 200, angle: 0 }, rightHand: { x: 180, y: 200, angle: 0 } },
          { frame: 10, leftHand: { x: 140, y: 200, angle: 45 }, rightHand: { x: 160, y: 200, angle: -45 } },
          { frame: 20, leftHand: { x: 120, y: 200, angle: 0 }, rightHand: { x: 180, y: 200, angle: 0 } }
        ]
      }
    };
  }
  
  draw() {
    this.ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);
    
    if (this.options.backgroundColor !== 'transparent') {
      this.ctx.fillStyle = this.options.backgroundColor;
      this.ctx.fillRect(0, 0, this.canvas.width, this.canvas.height);
    }
    
    this.drawBody();
    this.drawHead();
    this.drawHands();
  }
  
  drawHead() {
    const { x, y, size } = this.avatarState.head;
    this.ctx.fillStyle = '#ffdbac';
    this.ctx.beginPath();
    this.ctx.arc(x, y, size / 2, 0, Math.PI * 2);
    this.ctx.fill();
    
    this.ctx.fillStyle = '#000';
    this.ctx.beginPath();
    this.ctx.arc(x - 12, y - 4, 4, 0, Math.PI * 2);
    this.ctx.arc(x + 12, y - 4, 4, 0, Math.PI * 2);
    this.ctx.fill();
  }
  
  drawBody() {
    const { x, y, width, height } = this.avatarState.body;
    this.ctx.fillStyle = '#4a90e2';
    this.ctx.fillRect(x - width / 2, y, width, height);
  }
  
  drawHands() {
    const left = this.avatarState.leftHand;
    const right = this.avatarState.rightHand;
    
    this.ctx.fillStyle = '#ffdbac';
    
    this.ctx.save();
    this.ctx.translate(left.x, left.y);
    this.ctx.rotate(left.angle * Math.PI / 180);
    this.ctx.fillRect(-12, -8, 24, 16);
    this.ctx.restore();
    
    this.ctx.save();
    this.ctx.translate(right.x, right.y);
    this.ctx.rotate(right.angle * Math.PI / 180);
    this.ctx.fillRect(-12, -8, 24, 16);
    this.ctx.restore();
  }
  
  animateSign(signName) {
    const sign = this.signDatabase[signName.toLowerCase()];
    
    if (!sign) {
      console.warn(`Sign "${signName}" not found`);
      return Promise.resolve();
    }
    
    return new Promise((resolve) => {
      this.currentSign = sign;
      this.animationFrame = 0;
      this.isAnimating = true;
      
      const animate = () => {
        if (this.animationFrame >= sign.frames) {
          this.isAnimating = false;
          this.currentSign = null;
          this.animationFrame = 0;
          this.draw();
          resolve();
          return;
        }
        
        this.updateAvatarState(sign);
        this.draw();
        
        this.animationFrame++;
        requestAnimationFrame(animate);
      };
      
      animate();
    });
  }
  
  updateAvatarState(sign) {
    let currentKeyframe = sign.keyframes[0];
    let nextKeyframe = sign.keyframes[1];
    
    for (let i = 0; i < sign.keyframes.length - 1; i++) {
      if (this.animationFrame >= sign.keyframes[i].frame && 
          this.animationFrame < sign.keyframes[i + 1].frame) {
        currentKeyframe = sign.keyframes[i];
        nextKeyframe = sign.keyframes[i + 1];
        break;
      }
    }
    
    const frameDiff = nextKeyframe.frame - currentKeyframe.frame;
    const currentFrame = this.animationFrame - currentKeyframe.frame;
    const t = frameDiff > 0 ? currentFrame / frameDiff : 0;
    
    if (currentKeyframe.leftHand) {
      this.avatarState.leftHand = {
        x: this.lerp(currentKeyframe.leftHand.x, nextKeyframe.leftHand.x, t),
        y: this.lerp(currentKeyframe.leftHand.y, nextKeyframe.leftHand.y, t),
        angle: this.lerp(currentKeyframe.leftHand.angle, nextKeyframe.leftHand.angle, t)
      };
    }
    
    if (currentKeyframe.rightHand) {
      this.avatarState.rightHand = {
        x: this.lerp(currentKeyframe.rightHand.x, nextKeyframe.rightHand.x, t),
        y: this.lerp(currentKeyframe.rightHand.y, nextKeyframe.rightHand.y, t),
        angle: this.lerp(currentKeyframe.rightHand.angle, nextKeyframe.rightHand.angle, t)
      };
    }
  }
  
  lerp(a, b, t) {
    return a + (b - a) * t;
  }
  
  async animateText(text) {
    const words = text.toLowerCase().split(/\s+/);
    
    for (const word of words) {
      if (this.signDatabase[word]) {
        await this.animateSign(word);
        await this.sleep(300);
      }
    }
  }
  
  sleep(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
  }
}







