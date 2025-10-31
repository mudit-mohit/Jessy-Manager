from ultralytics import YOLO
import os

def train_loto_model():
    # Load a pretrained YOLOv8n model
    model = YOLO("yolov8n.pt")  
    
    # Train the model
    results = model.train(
        data="/Users/appdev/Downloads/jessy-manager/LOTO Recognition.v3i.yolov8/data.yaml", 
        epochs=50,                 
        imgsz=640,                 
        batch=8,                  
        name="loto_detection",    
        patience=10,               
        save=True,                 
        plots=True,                
        device="cpu",              
        
        # Hyperparameters tuned for small datasets
        lr0=0.01,                 
        weight_decay=0.0005,      
        mosaic=0.5,               
        mixup=0.1,                
        
        # Data augmentation
        hsv_h=0.015,              
        hsv_s=0.7,                
        hsv_v=0.4,                
        degrees=10,               
        translate=0.1,            
        scale=0.5,                
        shear=0.0,                
        perspective=0.0,          
        flipud=0.0,               
        fliplr=0.5,               
        
        # Workers for data loading
        workers=4,              
    )
    
    return results

if __name__ == "__main__":
    dataset_path = "/Users/appdev/Downloads/jessy-manager/LOTO Recognition.v3i.yolov8"  
    if not os.path.exists(dataset_path):
        print(f"Dataset not found at {dataset_path}")
        print("Please check your dataset path.")
    else:
        print("Starting LOTO detection training on CPU...")
        print("Note: CPU training will be slower than GPU training 🚀")
        results = train_loto_model()
        print("✅ Training completed!")
        print("📦 Best model saved at: runs/detect/loto_detection/weights/best.pt")